-- Read-only CET experiment. Toggle capture with a user-assigned hotkey.
local recording = false
local requestSent = false

-- The simulator checks in only when it draws. Fall back to game messages
-- when the HUD is hidden, unavailable or has stopped rendering.
local hudAge = math.huge
local notice
local function feedback(label, category, tone)
	local message = "CyberCycle | " .. label
	print(message)
	notice = { title = category or "CYBERCYCLE", text = label, tone = tone or "info", remaining = 4 }
	if hudAge < 0.25 then return end
	local ok, reason = pcall(function()
		Game.GetPlayer():SetWarningMessage(message, gameSimpleMessageType.Neutral)
	end)
	if not ok then print("CCPose HUD error: " .. tostring(reason)) end
end
local elapsed = 0
local nextSample = 0
local samples = {}
local capture = {}

-- Mirror _capture_points and the elevation part of _distance_path.
-- Only the final two metre samples can still change as the trace grows.
function capture.reset()
	capture.last = nil
	capture.previous = nil
	capture.stamp = nil
	capture.distance = 0
	capture.height = {}
	capture.fixedGain = 0
	capture.gain = 0
	capture.problem = nil
	capture.showHud = true
end
capture.reset()

function capture.add(line)
	local fields = {}
	for value in line:gmatch("%S+") do table.insert(fields, value) end
	local stamp = tonumber(fields[2])
	if capture.stamp and stamp <= capture.stamp then capture.reset() end
	capture.stamp = stamp
	if capture.problem or fields[3] == "unmounted" or fields[3] == "no-player" then return end
	for i = 3, 8 do
		local value = tonumber(fields[i])
		if not value or not (math.abs(value) < math.huge) then
			capture.problem = "Invalid pose"
			return
		end
		fields[i] = value
	end
	local x, y, z, fx, fy = unpack(fields, 3, 7)
	if math.sqrt(fx*fx + fy*fy) < 0.1 then capture.problem = "Invalid heading" return end
	local last = capture.last
	capture.last = {x=x, y=y, z=z, t=stamp}
	if not last then return end
	local dx, dy = x-last.x, y-last.y
	local step = math.sqrt(dx*dx + dy*dy)
	if stamp-last.t > 0.5 or step > 10 then capture.problem = "Trace gap" return end
	if step == 0 then return end
	local start = capture.distance
	capture.distance = start + step
	local h = capture.height
	for metre = #h, math.floor(capture.distance) do
		local i = metre + 1
		h[i] = last.z + (metre-start)/step * (z-last.z)
		if i == 2 then
			capture.fixedGain = math.max(0, h[2]-h[1])
		elseif i >= 5 then
			local smooth = (h[i-4] + 2*h[i-3] + 3*h[i-2] + 2*h[i-1] + h[i])/9
			capture.fixedGain = capture.fixedGain + math.max(0, smooth-(capture.previous or h[2]))
			capture.previous = smooth
		end
	end
	capture.gain = capture.fixedGain
	for i = math.max(3, #h-1), #h do
		local before = i == #h-1 and capture.previous or h[i-1]
		capture.gain = capture.gain + math.max(0, h[i]-before)
	end
end
local driveSamples = {}
local events = {}
local queued = 0
local mounts = 0
local failures = 0
local hookStatus = {}
local mountedId
local lastMode
local nextCommandCheck = 0
local reportedTypes = {}
local autonomousType = "AIVehicleDriveToPointAutonomousCommand"

local function commandSummary(agent, base)
	local key = CName.new(base)
	local command = agent:GetEnqueuedOrExecutingCommand(key, true)
	local executing = agent:IsCommandExecuting(key, true)
	if not command then return base .. " match=none executing=" .. tostring(executing) end
	local name = NameToString(command:GetClassName())
	local state = agent:GetCommandState(command)
	if not reportedTypes[name] then
		reportedTypes[name] = true
		local ok, report = pcall(DumpType, name, true)
		table.insert(events, "Command type " .. name .. "\n" .. tostring(report))
		if not ok then print("CCPose command type unavailable: " .. name) end
	end
	local summary = string.format("%s match=%s executing=%s state=%s", base, name, tostring(executing), tostring(state))
	if base == autonomousType and name == autonomousType then
		local ok, values = pcall(function()
			return string.format(" minSpeed=%.4f maxSpeed=%.4f", command.minSpeed, command.maxSpeed)
		end)
		summary = summary .. (ok and values or " speed fields unavailable")
	end
	return summary
end

local function sampleCommands(vehicle, mode, changed)
	if not changed and elapsed < nextCommandCheck then return end
	nextCommandCheck = elapsed + 0.5
	local ok, agent = pcall(function() return vehicle:GetAIComponent() end)
	if not ok or not agent then
		table.insert(events, string.format("%.3f agent unavailable %s", elapsed, tostring(agent)))
		return
	end
	for _, base in ipairs({ autonomousType, "AIVehicleCommand", "AICommand" }) do
		local read, result = pcall(commandSummary, agent, base)
		local summary = read and result or (base .. " error " .. tostring(result))
		table.insert(events, string.format("%.3f command mode=%s %s", elapsed, tostring(mode), summary))
	end
end
local previousEvent
local matchingEvents = 0
local droppedGroups = 0
local actions = {}
local actionTimes = {}
local routeTrial
local guide
local routeStopped
local pausedVehicle
local function endRoute(reason)
	if not routeTrial then return end
	if reason == "Paused" or reason == "Rider override" or reason == "Need manual throttle" then
		pausedVehicle = routeTrial.id
		reason = "Paused | Toggle route to resume"
	end
	routeTrial = nil
	routeStopped = true
	guide = { hint = "Manual steering | " .. reason, stopReason = reason }
	local file = io.open("route-pose.txt", "w")
	if file then
		file:write("stop\n")
		file:close()
	end
	table.insert(events, string.format("%.3f route stop %s", elapsed, reason))
	feedback("Manual steering | " .. reason, "MANUAL STEERING", "warning")
end
local recovery
local window
local laneState
local discoveryRows = 0
local actionErrors = 0
local lastPin
local nextPinCheck = 0
local selector = require("selector")
local routeUi = {
	captureName = "capture-" .. os.date("%Y%m%d-%H%M%S"),
	routeName = "route-" .. os.date("%Y%m%d-%H%M%S"),
	loadName = "",
	status = "Start the route helper to save or load",
	laps = false,
	lapCount = 1,
	routes = {},
	routeIndex = 1,
}

local function queueRouteRequest(command, name)
	local trimmed = (name or ""):gsub("^%s+", ""):gsub("%s+$", "")
	if trimmed == "" and command ~= "lap_mode" then
		feedback("Enter a name")
		return
	end
	if routeTrial and command == "load_route" then
		feedback("Pause route before loading")
		return
	end
	if routeUi.waiting and routeUi.waiting < 3 then return end
	-- Clear the old acknowledgement even when repeating an identical request.
	local status = io.open("ui-status.txt", "w")
	if not status then routeUi.status = "Route status unavailable" return end
	status:close()
	local file, reason = io.open("ui-request.txt", "w")
	if not file then
		feedback("Route UI unavailable")
		print("CCPose route request failed: " .. tostring(reason))
		return
	end
	local written, writeError = file:write(command .. " " .. trimmed .. "\n")
	local closed, closeError = file:close()
	if not written or not closed then
		feedback("Route UI unavailable")
		print("CCPose route request failed: " .. tostring(writeError or closeError))
		return
	end
	routeUi.waiting = 0
	routeUi.status = "Requested: " .. command .. " " .. trimmed
	feedback("Route request sent")
end

local function safeInputText(label, value)
	local ok, first, second = pcall(ImGui.InputText, label, value, 80)
	if not ok then ok, first, second = pcall(ImGui.InputText, label, value) end
	if ok then
		if type(first) == "boolean" then
			if type(second) == "string" then return first, second end
			return false, value
		end
		if type(first) == "string" then return first ~= value, first end
		if type(second) == "string" then return second ~= value, second end
		return false, value
	end
	print("CCPose route panel input error: " .. tostring(first))
	return false, value
end

local function refreshRouteList()
	local file = io.open("ui-routes.txt", "r")
	if not file then return end
	local rows = {}
	for line in file:lines() do
		local name = (line or ""):gsub("^%s+", ""):gsub("%s+$", "")
		if name ~= "" then table.insert(rows, name) end
	end
	file:close()
	routeUi.routes = rows
	if #rows == 0 then
		routeUi.routeIndex = 1
		return
	end
	if routeUi.routeIndex < 1 then routeUi.routeIndex = 1 end
	if routeUi.routeIndex > #rows then routeUi.routeIndex = #rows end
	if routeUi.loadName == "" then routeUi.loadName = rows[routeUi.routeIndex] end
end

local function readPin()
	local system = Game.GetMappinSystem()
	local pin = system:GetMappin(system:GetManuallyTrackedMappinID())
	if not pin then return nil end
	local point = pin:GetWorldPosition()
	return { x = point.x, y = point.y }
end

local function samplePin(position)
	if elapsed < nextPinCheck then return end
	nextPinCheck = elapsed + 0.25
	local ok, pin = pcall(readPin)
	if not ok then
		table.insert(events, string.format("%.3f pin error %s", elapsed, tostring(pin)))
		nextPinCheck = math.huge
		return
	end
	if pin then lastPin = pin end
	local status = pin and "tracked" or "missing"
	if lastPin then
		local distance = math.sqrt((position.x - lastPin.x)^2 + (position.y - lastPin.y)^2)
		status = status .. string.format(" horizontal=%.2f", distance)
	end
	table.insert(events, string.format("%.3f pin %s", elapsed, status))
end

local function readAction(player, action)
	if player:GetEntityID().hash ~= Game.GetPlayer():GetEntityID().hash then return end
	local name = NameToString(action:GetName())
	local key = name:lower()
	local driving = key:find("brak") or key:find("acceler") or key:find("throttle")
		or key:find("autodrive") or key:find("gas") or key:find("decel")
		or key:find("steer") or key:find("vehicleturn") or key:find("vehiclemove")
		or key == "turnx" or key == "left_stick_x"
		or key == "moveleft" or key == "moveright" or key == "movex"
	local manualOverride = key == "moveleft" or key == "moveright"
		or key == "handbrake" or key:find("brak") or key:find("decel")
	if not driving and (elapsed > 15 or discoveryRows >= 500) then return end
	local value = action:GetValue()
	-- Regular deceleration can coexist with live route steering. Keep handbrake takeover.
	local serviceBrake = key ~= "handbrake" and (key:find("brak") or key:find("decel"))
	if serviceBrake then actions.serviceBrake = math.abs(value) > 0.05 end
	if routeTrial and not routeTrial.preview and math.abs(value) > 0.05 and
		((manualOverride and not serviceBrake) or key:find("autodrive")) then
		endRoute("Rider override")
	end
	if window and manualOverride
		and math.abs(value) > 0.05 then
		window.cancel = "Rider override"
	end
	if recovery then
		if manualOverride and math.abs(value) > 0.05 then
			recovery.cancel = "rider override"
		elseif key == "turnx" then
			if recovery.released and math.abs(value) > 0.05 then
				recovery.cancel = "new steering input"
			elseif value * recovery.sign > 0.9 then
				recovery.observed = true
			elseif recovery.observed and math.abs(value) < 0.05 then
				recovery.released = true
			elseif value * recovery.sign < -0.05 then
				recovery.cancel = "opposite input"
			end
		end
	end
	local old = actions[name]
	if old == value or (old and math.abs(old - value) < 0.05 and value ~= 0) then return end
	actions[name] = value
	actions[key] = value
	actionTimes[name] = elapsed
	actionTimes[key] = elapsed
	if not driving then discoveryRows = discoveryRows + 1 end
	table.insert(events, string.format("%.3f input %s %.4f", elapsed, name, value))
end

local function readEvent(receiver, event)
	if not mountedId or receiver:GetEntityID().hash ~= mountedId then return end
	local class = event:GetClassName()
	local name = NameToString(class)
	matchingEvents = matchingEvents + 1
	-- Combine repeated callbacks within a single update, retaining their count.
	if previousEvent and previousEvent.time == elapsed and previousEvent.name == name then
		previousEvent.count = previousEvent.count + 1
		events[previousEvent.index] = previousEvent.line .. " count=" .. previousEvent.count
	elseif #events < 10000 then
		local line = string.format("%.3f event %s", elapsed, name)
		table.insert(events, line)
		previousEvent = { time = elapsed, name = name, count = 1, index = #events, line = line }
	else
		droppedGroups = droppedGroups + 1
		return
	end
	if class ~= CName.new("vehicleDriveToPointEvent") then return end
	local pos = event.targetPos
	table.insert(events, string.format("%.3f driveToPoint traffic=%s speed=%.4f target=%.2f %.2f %.2f",
		elapsed, tostring(event.useTraffic), event.speedInTraffic, pos.x, pos.y, pos.z))
end

registerForEvent("onInit", function()
	local observed, problem = pcall(Observe, "PlayerPuppet", "OnAction", function(player, action)
		if not recording or not mountedId then return end
		local ok, reason = pcall(readAction, player, action)
		if not ok then
			endRoute("Input unavailable")
			if actionErrors == 0 then table.insert(events, "input error " .. tostring(reason)) end
			actionErrors = actionErrors + 1
		end
	end)
	table.insert(hookStatus, observed and "OnAction requested" or "OnAction failed " .. tostring(problem))
	local function watch(method, callback)
		local ok, reason = pcall(Observe, "vehicleBaseObject", method, callback)
		table.insert(hookStatus, method .. (ok and " requested" or " failed " .. tostring(reason)))
	end
	watch("OnMountingEvent", function()
		if recording then mounts = mounts + 1 end
	end)
	watch("QueueEvent", function(receiver, event)
		if not recording then return end
		queued = queued + 1
		local ok, reason = pcall(readEvent, receiver, event)
		if not ok then
			if failures == 0 then table.insert(events, tostring(reason)) end
			failures = failures + 1
		end
	end)
end)

local inspectionPending = false

registerHotkey("cybercycle_controller", "CyberCycle: inspect driving controls", function()
	local reports = {}
	local function inspect(name, reader)
		local ok, result = pcall(reader)
		table.insert(reports, name .. "\n" .. tostring(result))
		if not ok then print("CCPose unavailable: " .. name) end
	end
	for _, name in ipairs({
		"vehicleController", "vehicleBaseObject", "vehicleSystem", "gameVehicleSystem",
		"vehicleAutoDriveSystem", "vehicleAutoDriveComponent", "vehicleDriveToPointEvent",
		"AICommand", "AIVehicleDriveToCommand", "AIVehicleFollowCommand",
		"AIComponent", "vehicleAVBaseObject", "vehicleDriveOnSplineEvent",
		"AIVehicleAgent", "AIVehicleDriveToPointCommand", "AIVehicleCommand",
		"AICommandEvent", "AIVehicleDriveOnSplineCommand", "AIVehicleStopCommand",
		"AIDriveToPointAutonomousUpdate", "AIDrivePatrolUpdate", autonomousType,
		"vehiclePhysicsData", "vehicleInput", "vehicleDriveModelData",
		"vehicleWheeledBaseObject", "vehicleBikeBaseObject", "gameinputScriptListenerAction"
	}) do
		inspect(name, function() return DumpType(name, true) end)
	end
	inspect("Game vehicle system", function() return Dump(Game.GetVehicleSystem(), true) end)
	inspect("Mounted driving agent", function()
		local player = Game.GetPlayer()
		local vehicle = player and Game.GetMountedVehicle(player)
		if not vehicle then return "No mounted vehicle" end
		local agent = vehicle:GetAIComponent()
		if not agent then return "No vehicle AI component" end
		return Dump(agent, true)
	end)
	inspect("Map pins", function() return Dump(Game.GetMappinSystem(), true) end)
	inspect("Navigation", function() return Dump(Game.GetNavigationSystem(), true) end)
	local file, reason = io.open("driving-api.txt", "w")
	if not file then
		print("CCPose inspection failed: " .. tostring(reason))
		return
	end
	local written, writeError = file:write(table.concat(reports, "\n"))
	local closed, closeError = file:close()
	if written and closed then
		print("CCPose saved driving-api.txt")
	else
		print("CCPose inspection failed: " .. tostring(writeError or closeError))
	end
end)

local function inspectVehicle(vehicle)
	local report = tostring(Dump(vehicle, true))
	if #report < 20 then error("No vehicle type details available") end
	local file, reason = io.open("vehicle-api.txt", "w")
	if not file then error(reason) end
	local written, writeError = file:write(report)
	local closed, closeError = file:close()
	if not written or not closed then error(writeError or closeError) end
	print("CCPose saved vehicle-api.txt")
end

local function saveCapture(name, rows)
	local file, reason = io.open(name, "a")
	if not file then error(reason) end
	local written, writeError = file:write(table.concat(rows, "\n"), "\n")
	local closed, closeError = file:close()
	if not written or not closed then error(writeError or closeError) end
end

local function stopCapture()
	local endedTrial = routeTrial ~= nil
	endRoute("Capture ended")
	window = nil
	recovery = nil
	recording = false
	local ok, reason = pcall(saveCapture, "captures.txt", samples)
	local message = "CCPose recording=false"
	table.insert(events, "inputErrors=" .. actionErrors)
	table.insert(events, string.format("mountedEvents=%d dropped=%d", matchingEvents, droppedGroups))
	table.insert(events, string.format("mounts=%d queued=%d errors=%d", mounts, queued, failures))
	local exported, problem = pcall(saveCapture, "driving-events.txt", events)
	if not exported then print("CCPose event export failed: " .. tostring(problem)) end
	if ok then
		message = message .. " saved " .. #samples .. " samples"
		if #driveSamples > 0 then
			local saved, failure = pcall(saveCapture, "drive.txt", driveSamples)
			if not saved then message = message .. " drive export failed: " .. tostring(failure) end
		end
	else
		message = message .. " export failed: " .. tostring(reason)
	end
	local result = ok and ("Capture stopped  |  Logged " .. #samples .. " samples") or "Capture export failed - check CET"
	feedback(result, endedTrial and "MANUAL STEERING" or "CAPTURE", ok and "info" or "error")
	print(message)
	spdlog.info(message)
	samples = {}
	driveSamples = {}
end

-- Las Palapas No Vacancy sign. Positive offset is left of the reference.
-- The original hotel chord remains the coordinate frame for segment bounds and height.
local references = {
	original = { offset = 0, gradient = 0 },
	manualV12 = { offset = 2.0789453024, gradient = -0.0055728444 },
}
local activeReference = "manualV12"

local function routePose(position, forward)
	local ux, uy = -0.62191861, -0.78308189
	local dx, dy = position.x + 1322.9315, position.y + 3683.915
	local along = ux * dx + uy * dy
	local side = ux * dy - uy * dx
	local heading = ux * forward.x + uy * forward.y
	local slope = ux * forward.y - uy * forward.x
	local line = references[activeReference]
	local m = line.gradient
	local scale = math.sqrt(1 + m * m)
	return along, (side - line.offset - along * m) / scale,
		(heading + m * slope) / scale, (slope - m * heading) / scale
end

-- Relative to the same straight used by the tap controller. Left is screen left.
local guideError
local function updateGuide(position, forward, speed)
	local along, side, heading, slope = routePose(position, forward)
	if along < -15 or along > 106 or math.abs(side) > 12
		or math.abs(position.z - 55.3944 - along * 0.018) >= 2 then
		guide = { hint = "Outside the hotel straight" }
		return
	end
	if heading <= 0.7 then
		guide = { hint = "Face the recorded direction" }
		return
	end
	local label = "Parallel"
	if slope > 0.018 then label = "Aiming left"
	elseif slope < -0.018 then label = "Aiming right" end
	local status = "On line"
	if math.abs(side) > 0.25 then
		status = string.format("Line %.1f to %s", math.abs(side), side > 0 and "RIGHT" or "LEFT")
	end
	local stage = "Test section"
	if along < 12 then stage = "Approach"
	elseif along > 75 then stage = "Past test section" end
	if window then stage = "Watching"
	elseif recovery then stage = "Correcting"
	elseif requestSent then stage = "Manual" end
	guide = { side = side, label = label, status = status, stage = stage, speed = speed }
end

local guideFlags
local function drawGuide()
	if guide.hint then
		ImGui.Text("CyberCycle | " .. guide.hint)
		return
	end
	ImGui.Text("CyberCycle   |   " .. guide.stage)
	ImGui.Dummy(330, 1)
	local row = ImGui.GetCursorPosY()
	ImGui.SetCursorPosX(170)
	ImGui.TextColored(0.25, 1, 0.95, 1, "|")
	ImGui.SetCursorPosY(row + ImGui.GetTextLineHeight())
	ImGui.SetCursorPosX(170 - math.max(-3, math.min(3, guide.side)) * 50)
	ImGui.TextColored(1, 0.8, 0.25, 1, "^")
	ImGui.Text(guide.status .. "   |   " .. guide.label)
	if not window and not recovery and not requestSent then
		local pace = guide.speed < 6 and "Slow" or (guide.speed > 9 and "Fast" or "In range")
		ImGui.Text("Test pace: " .. pace)
	end
end

local function renderGuide()
	local width = GetDisplayResolution()
	-- CET 1.40 lacks the Lua bit library. These flag groups do not overlap.
	if not guideFlags then
		local flags = ImGuiWindowFlags
		local decoration = flags.NoDecoration or (flags.NoTitleBar + flags.NoResize + flags.NoScrollbar + flags.NoCollapse)
		local inputs = flags.NoInputs or (flags.NoMouseInputs + flags.NoNavInputs + flags.NoNavFocus)
		guideFlags = decoration + inputs + flags.NoSavedSettings + flags.AlwaysAutoResize
	end
	ImGui.SetNextWindowPos(width * 0.5, 45, ImGuiCond.Always, 0.5, 0)
	local visible = ImGui.Begin("CyberCycle line guide", guideFlags)
	local ok, reason = true, nil
	if visible then ok, reason = pcall(drawGuide) end
	ImGui.End()
	if not ok then error(reason) end
end

registerForEvent("onDraw", function()
	if not recording or not guide or guideError or hudAge < 0.25 then return end
	local ok, reason = pcall(renderGuide)
	if not ok then
		guideError = true
		table.insert(events, "guide error " .. tostring(reason))
		feedback("Guide unavailable - check CET")
	end
end)

local function correction(position, forward, speed)
	local along, side, heading, slope = routePose(position, forward)
	if not (along >= 12) then return nil, "Too early" end
	if not (along <= 75) then return nil, "Past test section" end
	if not (math.abs(side) <= 1.75) then return nil, "Too far from line" end
	if not (math.abs(position.z - 55.3944 - along * 0.018) < 1.5) then return nil, "Wrong elevation" end
	if not (heading > 0.998) then return nil, "Face along the road" end
	if not (speed >= 4) then return nil, "Too slow" end
	if not (speed <= 9) then return nil, "Too fast" end
	local forecast = side + 18 * slope / heading
	local details = string.format("along=%.2f side=%.2f forecast=%.2f speed=%.2f", along, side, forecast, speed)
	if math.abs(forecast) < 0.65 then return nil, "Already aligned", details end
	if not (math.abs(forecast) <= 2) then return nil, "Excess drift", details end
	return forecast > 0 and "right" or "left", details
end

local function sendRequest(direction, speed, geometry)
	local file, reason = io.open("pulse-request.txt", "w")
	if not file then return nil, reason end
	local written, writeError = file:write(string.format("%s %.5f%s\n", direction, speed, geometry or ""))
	local closed, closeError = file:close()
	if not written or not closed then return nil, writeError or closeError end
	return true
end

local function checkRecovery()
	local pending = recovery
	if pending.cancel then return pending.cancel end
	local age = elapsed - pending.start
	if age > 2.1 then return "timeout" end
	local player = Game.GetPlayer()
	local vehicle = player and Game.GetMountedVehicle(player)
	if not vehicle or vehicle:GetEntityID().hash ~= pending.id
		or not vehicle:IsPlayerDriver() or vehicle:IsAutoDriveModeEnabled() then return "vehicle changed" end
	if not pending.released then
		if age > 0.5 then return "no confirmed release" end
		return
	end
	local speed = vehicle:GetCurrentSpeed()
	local pos = vehicle:GetWorldPosition()
	local along, side, heading, slope = routePose(pos, vehicle:GetWorldForward())
	if not (speed >= 3 and speed <= 11 and heading > 0.993 and along >= 12 and along <= 93
		and math.abs(pos.z - 55.3944 - along * 0.018) < 1.5) then return "outside recovery limits" end
	local remaining = side * pending.sign
	local inward = -slope * pending.sign / heading
	if not (remaining > 0 and remaining < 2) then return "line crossed or too far" end
	if age < 0.35 or inward < 0.035 then return end
	if remaining > speed * inward * 0.55 + 0.08 then return end
	local direction = pending.sign == 1 and "left" or "right"
	local geometry = string.format(" %.6f %.6f", inward, remaining)
	local sent, reason = sendRequest("return-" .. direction, speed, geometry)
	if not sent then return tostring(reason) end
	return string.format("%s requested side=%.3f inward=%.4f speed=%.2f", direction, side, inward, speed)
end

local function manualVehicle()
	local player = Game.GetPlayer()
	local vehicle = player and Game.GetMountedVehicle(player)
	if not vehicle or not vehicle:IsPlayerDriver() or vehicle:IsAutoDriveModeEnabled() then
		return nil
	end
	return vehicle
end

local function manualInput()
	local function active(name, threshold)
		local seen = actionTimes[name]
		if not seen or elapsed - seen > 0.25 then return false end
		return math.abs(actions[name] or 0) > threshold
	end
	return active("moveleft", 0.05) or active("moveright", 0.05)
end

-- Separate opt-in telemetry for the distance follower. No throttle or brake writes.
local function publishRoute()
	local vehicle = manualVehicle()
	if not vehicle or vehicle:GetEntityID().hash ~= routeTrial.id then return "Vehicle changed" end
	if elapsed - routeTrial.start >= 30 * 60 then return "Time limit" end
	local position, forward = vehicle:GetWorldPosition(), vehicle:GetWorldForward()
	local speed = vehicle:GetCurrentSpeed()
	if speed < 0 and speed > -0.2 then speed = 0 end
	if speed < -0.1 then return "Speed invalid" end
	local file, reason = io.open("route-pose.txt", "w")
	if not file then return tostring(reason) end
	local written, failure = file:write(routeTrial.resuming and "resume " or "", string.format("%.4f %.5f %.5f %.5f %.6f %.6f %.5f%s\n",
		elapsed, position.x, position.y, position.z, forward.x, forward.y, speed,
		routeTrial.preview and " preview" or (actions.serviceBrake and " braking" or "")))
	local closed, problem = file:close()
	if not written or not closed then return tostring(failure or problem) end
	routeTrial.next = elapsed + 0.05
	local status = io.open("route-status.txt", "r")
	if status then
		local line = status:read("*l")
		status:close()
		local when, message = (line or ""):match("^([%d.]+) (.+)$")
		local stamp = tonumber(when)
		if stamp and stamp >= routeTrial.start and stamp <= elapsed then
			-- "Resistance OFF" is a load warning inside an active steering row.
			local stopReason = message:match("^Steering | OFF | (.+)") or message:match("^Preview | OFF | (.+)")
			if stopReason then return stopReason end
			if elapsed - stamp >= 0.5 then return end
			local preview = message:find("Preview | ", 1, true) == 1
			if routeTrial.preview == nil then
				routeTrial.preview = preview
				table.insert(events, string.format("%.3f route preview=%s", elapsed, tostring(preview)))
			elseif routeTrial.preview ~= preview then
				return "Helper mode changed"
			end
			notice = nil
			guide = { hint = message }
			routeTrial.lastAck = elapsed
		end
	end
	if not routeTrial.lastAck and elapsed - routeTrial.start > 2 then return "Helper not connected" end
	if routeTrial.lastAck and elapsed - routeTrial.lastAck > 2.0 then return "Helper silent" end
end

registerHotkey("cybercycle_route", "CyberCycle: toggle recorded route trial", function()
	if selector.active then return end
	if routeTrial then endRoute("Paused") return end
	if not recording then feedback("Start capture first") return end
	if (requestSent and not pausedVehicle) or window or recovery then feedback("Use a fresh capture") return end
	local vehicle = manualVehicle()
	if not vehicle or manualInput() or actionErrors > 0 then feedback("Check manual controls") return end
	local id = vehicle:GetEntityID().hash
	if pausedVehicle and pausedVehicle ~= id then feedback("Resume on the same bike") return end
	routeTrial = { id = id, start = elapsed, next = elapsed, resuming = pausedVehicle ~= nil }
	pausedVehicle = nil
	routeStopped = false
	capture.showHud = false
	guide = { hint = "Waiting for route helper" }
	requestSent = true
	table.insert(events, string.format("%.3f route start", elapsed))
	feedback(routeTrial.resuming and "Resuming route" or "Route telemetry started", "ROUTE TRIAL")
end)

registerForEvent("onShutdown", function()
	endRoute("Mod stopped")
end)

local function openWindow()
	if requestSent then return "Already requested" end
	if window then
		window = nil
		return "Window cancelled"
	end
	local vehicle = manualVehicle()
	if not vehicle then return "Manual driving required" end
	if manualInput() then return "Center steering input" end
	local along = routePose(vehicle:GetWorldPosition(), vehicle:GetWorldForward())
	if along < -5 or along > 75 then return "Outside test section" end
	window = { id = vehicle:GetEntityID().hash, deadline = elapsed + 5, reason = "Waiting for line" }
	return "Watching line for 5 seconds"
end

local function checkWindow()
	local pending = window
	if pending.cancel then return pending.cancel end
	if elapsed >= pending.deadline then return "Expired: " .. pending.reason end
	local vehicle = manualVehicle()
	if not vehicle or vehicle:GetEntityID().hash ~= pending.id then return "Vehicle changed" end
	if manualInput() then return "Rider override" end
	local speed = vehicle:GetCurrentSpeed()
	local position, forward = vehicle:GetWorldPosition(), vehicle:GetWorldForward()
	local along, side = routePose(position, forward)
	if along > 75 or along < -5 then return "Outside test section" end
	if not pending.lastTime then
		pending.lastTime, pending.lastSpeed = elapsed, speed
		return
	end
	if elapsed - pending.lastTime < 0.2 then return end
	local slowing = speed < pending.lastSpeed - 0.25
	pending.lastTime, pending.lastSpeed = elapsed, speed
	local direction, details = correction(position, forward, speed)
	if not direction then
		pending.reason = details
		return
	end
	if speed < 6 or slowing then
		pending.reason = "Need steady speed"
		return
	end
	local sign = direction == "right" and 1 or -1
	if side * sign < 0.65 then
		pending.reason = "Need parallel offset"
		return
	end
	local sent, reason = sendRequest("start-" .. direction, speed)
	if not sent then return tostring(reason) end
	recovery = { start = elapsed, sign = sign, id = pending.id }
	requestSent = true
	return direction:upper() .. " requested", details
end

registerHotkey("cybercycle_trigger", "CyberCycle: steering test marker", function()
	if selector.active then return end
	if not recording then
		feedback("Start capture first")
		return
	end
	table.insert(events, string.format("%.3f steering-marker", elapsed))
	local ok, status, details = pcall(openWindow)
	local message = string.format("%.3f pulse %s %s", elapsed, tostring(status), details or "")
	table.insert(events, message)
	feedback(ok and status or "Probe error - check CET")
end)

registerHotkey("cybercycle_pose", "CyberCycle: toggle pose capture", function()
	if selector.active then return end
	if recording then
		stopCapture()
		return
	end
	events = { "Capture v17 reference=" .. activeReference .. " " .. table.concat(hookStatus, ", ") }
	pausedVehicle = nil
	routeStopped = false
	guide, guideError = nil, false
	window, laneState = nil, nil
	discoveryRows = 0
	nextCommandCheck, reportedTypes = 0, {}
	lastPin, nextPinCheck = nil, 0
	actions, actionTimes, actionErrors = {}, {}, 0
	mountedId, lastMode, previousEvent = nil, nil, nil
	matchingEvents, droppedGroups = 0, 0
	queued, mounts, failures = 0, 0, 0
	capture.reset()
	recording = true
	requestSent = false
	feedback("Capture started", "CAPTURE")
	elapsed = 0
	nextSample = 0
	local message = "CCPose recording=" .. tostring(recording)
	print(message)
	spdlog.info(message)
	inspectionPending = true
end)

function capture.totals()
	return string.format("%.2f mi  +%.0f ft gain", capture.distance / 1609.344, capture.gain / 0.3048)
end

local rideOverlay = false

local function parkedForSelector()
	if rideOverlay or recording or routeTrial or pausedVehicle or window or recovery or (routeUi.waiting and routeUi.waiting < 3) then
		return false
	end
	local player = Game.GetPlayer()
	if not player then return false end
	local vehicle = Game.GetMountedVehicle(player)
	if vehicle then
		return manualVehicle() and math.abs(vehicle:GetCurrentSpeed()) < 0.1
	end
	local v = player:GetVelocity()
	return v.x*v.x + v.y*v.y + v.z*v.z < 0.01
end

registerForEvent("onShutdown", selector.close)

local finishRow, finishPoll = nil, 0
local routeStatusPoll = 0
local routeListPoll = 0
local lapModePoll = 0
local lapCountPoll = 0
registerForEvent("onOverlayOpen", function()
	rideOverlay = true
	selector.close()
	endRoute("Overlay opened")
	if window then window.cancel = "Overlay opened" end
	if recovery then recovery.cancel = "Overlay opened" end
end)

registerForEvent("onUpdate", function(dt)
	hudAge = hudAge + dt
	if notice then
		notice.remaining = notice.remaining - dt
		if notice.remaining <= 0 then notice = nil end
	end
	selector.update(dt, parkedForSelector, feedback)
	finishPoll = finishPoll + dt
	routeStatusPoll = routeStatusPoll + dt
	routeListPoll = routeListPoll + dt
	lapModePoll = lapModePoll + dt
	lapCountPoll = lapCountPoll + dt
	if finishPoll >= 0.25 then
		finishPoll = 0
		local file = io.open("finish.txt", "r")
		finishRow = nil
		if file then
			finishRow = file:read("*l")
			file:close()
		end
	end
	if routeUi.waiting then routeUi.waiting = routeUi.waiting + dt end
	if routeUi.waiting and routeStatusPoll >= 0.25 then
		routeStatusPoll = 0
		local status = io.open("ui-status.txt", "r")
		if status then
			local reply = status:read("*l")
			status:close()
			local pending = io.open("ui-request.txt", "r")
			if pending then
				pending:close()
			elseif reply then
				routeUi.status = reply
				routeUi.waiting = nil
			end
		end
		if routeUi.waiting and routeUi.waiting >= 3 then
			routeUi.status = "No reply - check route helper (request pending)"
		end
	end
	if routeListPoll >= 1.0 then
		routeListPoll = 0
		refreshRouteList()
	end
	if lapModePoll >= 0.5 then
		lapModePoll = 0
		local file = io.open("ui-lap-mode.txt", "r")
		if file then
			local mode = (file:read("*l") or ""):lower()
			file:close()
			routeUi.laps = mode == "on"
		end
	end

	if not recording then return end
	elapsed = elapsed + dt
	if routeTrial then
		if not (dt > 0 and dt <= 2.0) then
			endRoute("Update interrupted")
		elseif elapsed >= routeTrial.next then
			local ok, result = pcall(publishRoute)
			if not ok or result then endRoute(tostring(result)) end
		end
	end
	if window then
		if dt > 0.15 or dt <= 0 then window.cancel = "Update interrupted" end
		local ok, status, details = pcall(checkWindow)
		if not ok or status then
			window = nil
			table.insert(events, string.format("%.3f window %s %s", elapsed, tostring(status), details or ""))
			feedback(ok and status or "Window cancelled")
		end
	end
	if recovery then
		if dt > 0.15 or dt <= 0 then recovery.cancel = "update interrupted" end
		local ok, result = pcall(checkRecovery)
		if not ok or result then
			recovery = nil
			table.insert(events, string.format("%.3f recovery %s", elapsed, tostring(result)))
			feedback(ok and result:match("^%a+ requested") or "Straightening skipped")
		end
	end
	if elapsed < nextSample then return end
	nextSample = elapsed + 0.1
	if not routeTrial and not routeStopped then guide = nil end
	mountedId = nil
	local ok, result = pcall(function()
		local player = Game.GetPlayer()
		if not player then return "no-player" end
		local vehicle = Game.GetMountedVehicle(player)
		if not vehicle then
			lastMode = nil
			return "unmounted"
		end
		mountedId = vehicle:GetEntityID().hash
		if inspectionPending then
			inspectionPending = false
			local inspected, reason = pcall(inspectVehicle, vehicle)
			if not inspected then print("CCPose inspection failed: " .. tostring(reason)) end
		end
		local position = vehicle:GetWorldPosition()
		if laneState ~= "unavailable" then
			local available, state = pcall(function()
				return string.format("inLane=%s trafficSlot=%s", tostring(vehicle:IsInTrafficLane()), tostring(vehicle:HasTrafficSlot()))
			end)
			if not available then state = "unavailable" end
			if state ~= laneState then
				table.insert(events, string.format("%.3f lane %s", elapsed, state))
				laneState = state
			end
		end
		samplePin(position)
		local forward = vehicle:GetWorldForward()
		local read, state = pcall(function()
			local mode = vehicle:IsAutoDriveModeEnabled()
			local speed = vehicle:GetCurrentSpeed()
			if not routeTrial and not routeStopped then updateGuide(position, forward, speed) end
			sampleCommands(vehicle, mode, mode ~= lastMode)
			if mode ~= lastMode then
				table.insert(events, string.format("%.3f mode=%s speed=%.5f", elapsed, tostring(mode), speed))
				lastMode = mode
			end
			return string.format("%.3f %s %.5f", elapsed, tostring(mode), speed)
		end)
		if read then
			table.insert(driveSamples, state)
		else
			table.insert(driveSamples, string.format("%.3f error %s", elapsed, tostring(state)))
		end
		return string.format("%.4f %.4f %.4f %.5f %.5f %.5f",
			position.x, position.y, position.z, forward.x, forward.y, forward.z)
	end)
	local line = string.format("CCPose %.3f %s", elapsed, tostring(result))
	spdlog.info(line)
	table.insert(samples, line)
	capture.add(line)
	if not ok or elapsed >= 35 * 60 then stopCapture() end
	if lapCountPoll >= 0.25 then
		lapCountPoll = 0
		local file = io.open("ui-lap-count.txt", "r")
		if file then
			local value = tonumber(file:read("*l") or "")
			file:close()
			if value and value >= 1 then routeUi.lapCount = math.floor(value) end
		end
	end
end)

-- The route helper remains responsible for releasing inputs and load.
-- This panel sends only a save request, scoped to one parked ride.
registerForEvent("onOverlayClose", function() rideOverlay = false end)

local selectedRide, historyResult, confirmRide, previousResult
local function rideRequest(path, key, label, action)
	if key and ImGui.Button(label) then
		local file = io.open(path, "w")
		if file then
			file:write(key .. " " .. action .. (path == "save-fit.txt" and "" or "!") .. "\n")
			file:close()
			if path == "history-job.txt" then
				local old = io.open("history-result.txt", "r")
				previousResult = old and old:read("*l")
				if old then old:close() end
			end
			historyResult = action == "upload" and "Saving before upload..." or "Reading local ride..."
			return true
		end
		historyResult = "Cannot write local request"
	end
end

local function drawHistory()
	local visible = ImGui.Begin("Ride History", ImGuiWindowFlags.AlwaysAutoResize)
	if visible then
		local list = io.open("history.txt", "r")
		if not list then
			ImGui.Text("Start the ride history bridge")
		elseif selectedRide then
			list:close()
			if ImGui.Button("Back to rides") then
				selectedRide = nil
				return ImGui.End()
			end
			ImGui.TextWrapped(selectedRide.label)
			local result = io.open("history-result.txt", "r")
			if result then
				local row = result:read("*l") or ""
				result:close()
				if row ~= previousResult then
					previousResult = nil
					historyResult = row:match("^" .. selectedRide.key .. " (.+)$") or historyResult
				end
			end
			ImGui.TextWrapped(historyResult or "")
			local label = selectedRide.label
			if not label:find("summary only") then
				if (label:find("interrupted") or label:find("reconstructed")) and label:find("journal") and not confirmRide then
					if historyResult and historyResult:find(" | ") and not historyResult:find("ambiguous") and not historyResult:find("Could not read") then
						if ImGui.Button("Confirm recovery from recorded samples") then confirmRide = true end
					end
				else
					rideRequest("history-job.txt", selectedRide.key, "Export FIT", "local")
					if not label:find("uploaded") then
						local retry = historyResult and historyResult:find("retry")
						rideRequest("history-job.txt", selectedRide.key, retry and "Retry upload" or "Upload to Tudo", "upload")
					end
				end
			end
		else
			ImGui.BeginChild("Local rides", 760, 300, false, ImGuiWindowFlags.HorizontalScrollbar)
			for line in list:lines() do
				local key, label = line:match("^(%x+) (.+)$")
				if key and ImGui.Button(label .. "##" .. key) then
					selectedRide = {key = key, label = label}
					confirmRide = false
					previousResult = nil
					local file = io.open("history-job.txt", "w")
					if file then
						file:write(key .. " view!\n")
						file:close()
					end
					historyResult = "Reading..."
				end
			end
			list:close()
			ImGui.EndChild()
		end
	end
	ImGui.End()
end

registerForEvent("onDraw", function()
	if selector.active then return end
	local width, height = GetDisplayResolution()
	if not routeTrial and finishRow then
		local state, key, title = finishRow:match("^(%a+) ([%w%-]+) (.+)$")
		if key and (rideOverlay or title:find("^Route complete")) then
			ImGui.SetNextWindowPos(width / 2, height * 0.72, ImGuiCond.Always, 0.5, 0)
			local visible = ImGui.Begin("CyberCycle  /  Ride", ImGuiWindowFlags.AlwaysAutoResize + ImGuiWindowFlags.NoSavedSettings + ImGuiWindowFlags.NoCollapse)
			if visible then
				ImGui.TextWrapped(title)
				if state == "result" and rideOverlay and title:find("retry") then
					rideRequest("finish-job.txt", key, "Retry upload", "upload")
				end
				if state == "result" and title:find("Export failed") then
					rideRequest("finish-job.txt", key, "Retry export", "local")
				end
				if state == "ready" then
					if rideOverlay then
						rideRequest("save-fit.txt", key, "Save FIT locally", "local")
						rideRequest("save-fit.txt", key, "Save & upload to Tudo", "upload")
					else
						ImGui.Text("Open CET to save your FIT file")
					end
				end
			end
			ImGui.End()
		end
	end
	if not rideOverlay then return end
	if not routeTrial then drawHistory() end
	ImGui.SetNextWindowPos(width * 0.05, height * 0.08, ImGuiCond.Always, 0, 0)
	local visible = ImGui.Begin("CyberCycle  /  Route library", ImGuiWindowFlags.AlwaysAutoResize + ImGuiWindowFlags.NoSavedSettings + ImGuiWindowFlags.NoCollapse)
	if visible then
		local state = recording and "Recording" or "Stopped"
		ImGui.Text(state .. "  " .. capture.totals())
		if capture.problem then ImGui.Text(capture.problem .. " - totals frozen") end
		ImGui.Text("Helper saves to exports/")
		ImGui.Text("Lap " .. tostring(routeUi.lapCount))
		if ImGui.Button(routeUi.laps and "Infinite laps: ON" or "Infinite laps: OFF") then
			queueRouteRequest("lap_mode", routeUi.laps and "off" or "on")
		end
		if ImGui.Button("Refresh route list") then queueRouteRequest("refresh", "routes") end
		if #routeUi.routes > 0 then
			ImGui.SameLine()
			if ImGui.Button("<") then
				routeUi.routeIndex = math.max(1, routeUi.routeIndex - 1)
				routeUi.loadName = routeUi.routes[routeUi.routeIndex]
			end
			ImGui.SameLine()
			if ImGui.Button(">") then
				routeUi.routeIndex = math.min(#routeUi.routes, routeUi.routeIndex + 1)
				routeUi.loadName = routeUi.routes[routeUi.routeIndex]
			end
			ImGui.SameLine()
			ImGui.Text(routeUi.routes[routeUi.routeIndex])
		end
		local edited
		edited, routeUi.captureName = safeInputText("Capture name", routeUi.captureName)
		if ImGui.Button("Save capture") then queueRouteRequest("save_capture", routeUi.captureName) end
		edited, routeUi.routeName = safeInputText("Route name", routeUi.routeName)
		if ImGui.Button("Save route from latest capture") then queueRouteRequest("save_route", routeUi.routeName) end
		edited, routeUi.loadName = safeInputText("Route to load", routeUi.loadName)
		if ImGui.Button("Load route") then queueRouteRequest("load_route", routeUi.loadName) end
		if routeUi.status and routeUi.status ~= "" then
			ImGui.Separator()
			ImGui.Text(routeUi.status)
		end
	end
	ImGui.End()
end)

local function rideNotice()
	hudAge = 0
	-- Keep the correction visible until the next trial or capture stop.
	if recording and guide and guide.stopReason and (not notice or notice.title == "MANUAL STEERING") then
		local reason = guide.stopReason
		local correction = reason:match("^Parked alignment | (.+)")
		if correction then return "ALIGN BIKE", correction, "warning" end
		return "MANUAL STEERING", reason, reason:find("QZ", 1, true) and "error" or "warning"
	end
	if notice then return notice.title, notice.text, notice.tone end
	if not recording or not guide then return end
	if routeTrial then
		local text = guide.hint or "Waiting for route helper"
		local mode, detail = text:match("^(%a+) | (.+)$")
		if not mode then return "ROUTE TRIAL", text, "info" end
		-- The route and resistance panels already carry distance and load.
		local lap, cues = detail:match("^(Lap %d+)%s*|%s*[%d.]+ / [%d.]+%s*|%s*(.+)$")
		local title = mode:upper() .. (lap and "  /  " .. lap or "")
		if text:find("Resistance OFF", 1, true) then title = "RES OFF" end
		local body = (cues or detail):gsub("Resistance OFF | ", "")
		return title, body, title == "RES OFF" and "error" or "info"
	end
	if guide.hint then return "LINE GUIDE", guide.hint, "warning" end
	local line = guide.status .. "   |   " .. guide.label
	if not window and not recovery and not requestSent then
		line = line .. "   |   Test pace: " .. (guide.speed < 6 and "Slow" or (guide.speed > 9 and "Fast" or "In range"))
	end
	return guide.stage:upper(), line, "info"
end

-- CyberCycleHUD reads this through CET GetMod, independently of ride telemetry.
return {
	rideNotice = rideNotice,
	selectorVisible = function() return selector.active end,
	captureStatus = function()
		if recording and capture.showHud then
			return capture.totals(), capture.problem
		end
	end
}
