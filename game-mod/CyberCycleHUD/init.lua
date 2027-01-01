-- Live read-only telemetry. Require a changing sequence after reload.
local hidden = false
local routeName, routeLength, routePoll = nil, nil, 1
-- Display-only grace across short gaps in the pose/status files.
local holdSeconds = 0.45
local lastMotion, lastGrade, motionAge, gradeAge = nil, nil, 1, 1
local function clearMotion()
	lastMotion, lastGrade = nil, nil
	motionAge, gradeAge = 1, 1
end
local data, previous, age, poll = {}, nil, 10, 0
registerForEvent("onUpdate", function(dt)
	age = age + dt
	motionAge, gradeAge = motionAge + dt, gradeAge + dt
	if age >= 0.65 then clearMotion() end
	routePoll = routePoll + dt
	if routePoll >= 0.5 then
		routePoll = 0
		local meta = io.open("ride-route.txt", "r")
		if meta then
			local path = meta:read("*l") or ""
			local length = tonumber(meta:read("*l"))
			meta:close()
			local name = path:match("([^/\\]+)%.json$")
			if name and length then
				if name ~= routeName or length ~= routeLength then clearMotion() end
				routeName, routeLength = name, length
			end
		end
	end
	poll = poll + dt
	if poll < 0.08 then return end
	poll = 0
	local file = io.open("ride.txt", "r")
	if not file then return end
	local line = file:read("*l")
	file:close()
	local row = {}
	for token in (line or ""):gmatch("%S+") do row[#row+1] = token end
	if (#row == 19 or #row == 18 or #row == 11) and row[1] ~= previous then
		if previous then
			if row[7] ~= data[7] or (tonumber(row[1]) or 0) <= (tonumber(previous) or 0) then clearMotion() end
			if tonumber(row[2]) and tonumber(row[5]) and tonumber(row[6]) then
				lastMotion, motionAge = row, 0
				if tonumber(row[4]) then lastGrade, gradeAge = row[4], 0 end
			elseif lastMotion and motionAge < holdSeconds then
				row[2], row[5], row[6] = lastMotion[2], lastMotion[5], lastMotion[6]
			end
			if tonumber(row[2]) and not tonumber(row[4]) and gradeAge < holdSeconds then
				row[4] = lastGrade
			end
			data, age = row, 0
		end
		previous = row[1]
	end
end)
local cyan = {0.33, 0.96, 0.93, 1}
local white = {0.97, 0.99, 1, 1}
local muted = {0.69, 0.78, 0.84, 1}
local amber = {1, 0.75, 0.35, 1}
local coral = {1, 0.47, 0.36, 1}
local navy = {0.035, 0.075, 0.13, 1}
local scale, flags

local function label(x, y, size, value, color)
	local fontScale = size * scale / ImGui.GetTextLineHeight()
	ImGui.SetWindowFontScale(fontScale)
	ImGui.SetCursorPosX(x * scale)
	ImGui.SetCursorPosY(y * scale)
	local ink = color or muted
	ImGui.TextColored(ink[1], ink[2], ink[3], ink[4], value or "--")
	ImGui.SetWindowFontScale(1)
end

local function panel(name, x, y, width, height, color, draw)
	ImGui.SetNextWindowPos(x, y, ImGuiCond.Always, 0, 0)
	ImGui.SetNextWindowSize(width * scale, height * scale, ImGuiCond.Always)
	ImGui.PushStyleColor(ImGuiCol.WindowBg, color[1], color[2], color[3], 0.97)
	local visible = ImGui.Begin("##CyberCycleSim" .. name, flags)
	local ok, reason = true, nil
	if visible then ok, reason = pcall(draw) end
	ImGui.End()
	ImGui.PopStyleColor()
	if not ok then error(reason) end
end

-- Draw integer-aligned segments with ImGui's solid button fill.
-- The containing panel has NoInputs. No font texture is magnified.
local segments = {
	["0"]="abcdef", ["1"]="bc", ["2"]="abdeg", ["3"]="abcdg", ["4"]="bcfg",
	["5"]="acdfg", ["6"]="acdefg", ["7"]="abc", ["8"]="abcdefg", ["9"]="abcdfg"
}
local bars = {
	a={2,0,24,5}, b={21,4,5,18}, c={21,25,5,18}, d={2,42,24,5},
	e={0,25,5,18}, f={0,4,5,18}, g={2,21,22,5}, dot={0,41,6,6}
}
local useSegments = true
local function digits(x, value, ink)
	local origin = x
	local function pixel(n) return math.floor(n * scale + 0.5) end
	local function bar(id, rect)
		local left, top = pixel(x + rect[1]), pixel(34 + rect[2])
		ImGui.SetCursorPosX(left)
		ImGui.SetCursorPosY(top)
		ImGui.Button(id, pixel(x + rect[1] + rect[3]) - left, pixel(34 + rect[2] + rect[4]) - top)
	end
	ImGui.PushStyleColor(ImGuiCol.Button, ink[1], ink[2], ink[3], 1)
	local function paint()
		for char in value:gmatch(".") do
			local id = "##digit" .. origin .. "_" .. x
			if char == "." then
				bar(id, bars.dot)
				x = x + 11
			else
				for key in segments[char]:gmatch(".") do bar(id .. key, bars[key]) end
				x = x + 31
			end
		end
	end
	local ok, reason = pcall(paint)
	ImGui.PopStyleColor()
	if not ok then error(reason) end
end

-- Keep related cues together. Only add a second line when the row needs it.
local function guidanceRows(text)
	local lines = {}
	local row = ""
	for cue in text:gmatch("[^|]+") do
		cue = cue:match("^%s*(.-)%s*$")
		local combined = row == "" and cue or row .. "   |   " .. cue
		if row ~= "" and #combined > 51 then
			lines[#lines + 1] = row
			row = cue
		else
			row = combined
		end
	end
	if row ~= "" then lines[#lines + 1] = row end
	return lines
end

local function render()
	local available, pose = pcall(GetMod, "CyberCyclePose")
	if available and pose and pose.selectorVisible and pose.selectorVisible() then return end
	local width, height = GetDisplayResolution()
	scale = math.min(width / 1481, height / 704)
	local f = ImGuiWindowFlags
	flags = (f.NoDecoration or (f.NoTitleBar + f.NoResize + f.NoScrollbar + f.NoCollapse))
		+ (f.NoInputs or (f.NoMouseInputs + f.NoNavInputs + f.NoNavFocus))
		+ f.NoSavedSettings + f.NoFocusOnAppearing + f.NoBringToFrontOnFocus
	local v = age < 0.65 and data or {}
	local armed = v[7] == "ARMED"
	local riding = tonumber(v[2]) ~= nil
	local lap = available and pose and pose.activeLap and pose.activeLap()
	local alignment = available and pose and pose.showAlignment and pose.showAlignment()
	local stale = not tonumber(v[3])
	local function fmt(i, pattern, factor)
		local n = tonumber(v[i])
		if n then return string.format(pattern, n * (factor or 1)) end
	end
	panel("Workout", 0, 0, 190, 145, navy, function()
		label(11, 6, 17, "CYBERCYCLE", cyan)
		label(133, 9, 11, "2077", white)
		label(11, 26, 12, riding and "LIVE RIDE" or "WAITING", amber)
		if lap then label(112, 26, 12, "LAP " .. tostring(lap), white) end
		for i, title in ipairs({"INTERVAL", "STEP", "TIME LEFT", "TARGET W", "INTENSITY"}) do
			label(11, 27 + i * 18, 12, title)
			label(138, 27 + i * 18, 12, "--")
		end
	end)
	local accent = armed and cyan or coral
	panel("Resistance", 0, 308 * scale, 190, 30, accent, function()
		label(8, 5, 18, armed and "RES ARMED" or (v[7] and "RES OFF" or "RES UNKNOWN"), navy)
	end)
	panel("Load", 0, 338 * scale, 190, 88, navy, function()
		label(9, 3, 15, armed and "ARMED" or (v[7] and "DISARMED" or "CHECK BIKE"), white)
		label(9, 24, 12, "LAST SENT   " .. (v[8] or "--"))
		label(9, 40, 12, v[7] == "OFF" and "RESTART TO REARM" or "PHYSICAL    N/A")
		label(9, 63, 12, stale and "QZ STALE / CHECK BIKE" or "QZ POWER LIVE", stale and coral or cyan)
	end)
	if available and pose and pose.captureStatus then
		local totals, problem = pose.captureStatus()
		if totals then
			panel("Capture", 0, 429 * scale, 190, 55, navy, function()
				label(11, 6, 13, problem and "FROZEN / " .. problem or "RECORDING", problem and coral or cyan)
				label(11, 26, 15, totals, white)
			end)
		end
	end
	local category, message, tone
	if available and pose and pose.rideNotice then category, message, tone = pose.rideNotice() end
	local manual = category == "MANUAL STEERING" or category == "ALIGN BIKE"
	local rows = message and guidanceRows(message) or {}
	local rideHeight = 154 + (#rows > 0 and (18 + 24 * #rows) or 0)
	panel("Ride", (width - 760 * scale) / 2, height - (rideHeight + 12) * scale, 760, rideHeight, navy, function()
		local function metric(x, title, value, size, color)
			label(x, 10, 17, title)
			if useSegments and size == 54 and tonumber(value) and #value <= 5 then
				local ok, errorText = pcall(digits, x, value, color or white)
				if not ok then
					useSegments = false
					print("CyberCycle digits: " .. tostring(errorText))
					label(x, 31, 28, value, color or white)
				end
			else
				label(x, 31, math.min(size, 28), value, color or white)
			end
		end
		metric(15, "MPH", v[2], 54)
		metric(142, "POWER W", v[3], 54, cyan)
		metric(276, "RPM", fmt(10, "%.0f"), 54)
		metric(384, "GEAR", nil, 28)
		metric(463, "BPM", nil, 28)
		metric(557, "MILES", fmt(5, "%.2f", 1/1609.344), 27)
		local seconds = tonumber(v[18])
		metric(646, "TIME", seconds and string.format("%d:%02d:%02d", math.floor(seconds/3600), math.floor(seconds/60)%60, seconds%60), 26)
		local stats = {"W/KG", "TSS", "KCAL~", "AVG W", "NP W", "UP FT"}
		for i, stat in ipairs(stats) do
			label(15 + (i - 1) * 123, 94, 16, stat .. " " .. (v[11+i] or "--"))
		end
		label(15, 129, 17, v[9] and v[9] ~= "--" and "BEND" or "--", amber)
		label(190, 129, 16, "TARGET " .. (v[9] or "--"), amber)
		if manual then
			label(342, 130, 15, "MANUAL", amber)
		elseif riding and alignment then
			label(342, 130, 15, "AUTO STEER", cyan)
			label(451, 131, 13, "LINE " .. v[11])
		end
		label(528, 128, 16, "")
		label(571, 135, 14, "", amber)
		label(623, 129, 16, "BRAKE --", white)
		if #rows > 0 then
			local ink = tone == "error" and coral or (tone == "warning" and amber or cyan)
			label(15, 166, 16, category, ink)
			for i, row in ipairs(rows) do
				label(186, 162 + 24 * (i - 1), math.min(21, 865 / #row), row, white)
			end
		end
	end)
	panel("Route", 0, 148 * scale, 190, 157, navy, function()
		local name = age < 0.65 and routeName
		local progress = tonumber(v[5])
		local total = tonumber(v[6]) or (name and routeLength)
		label(10, 5, 12, "ROUTE")
		label(10, 20, 15, name and name:sub(1, 22), white)
		label(10, 43, 12, "CHECKPOINT")
		label(104, 43, 12, progress and total and string.format("%d/%d", math.floor(progress), math.floor(total)))
		label(10, 64, 12, "TO GO / MI")
		label(122, 64, 12, total and string.format("%.2f", math.max(0, total-(progress or 0))/1609.344))
		label(10, 85, 12, "GRADE")
		label(10, 100, 24, fmt(4, "%+.1f%%"), white)
		local mode = stale and "QZ STALE" or (v[7] == "OFF" and "RES OFF" or (riding and "LIVE" or "READY"))
		label(10, 135, 12, "MODE            " .. mode, cyan)
	end)
end

registerHotkey("cybercycle_sim_view", "CyberCycle: toggle live HUD", function()
	hidden = not hidden
end)

registerForEvent("onDraw", function()
	if hidden then return end
	local ok, reason = pcall(render)
	if not ok then
		hidden = true
		print("CyberCycle live HUD error: " .. tostring(reason))
	end
end)
