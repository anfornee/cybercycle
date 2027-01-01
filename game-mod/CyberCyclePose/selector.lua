-- The Codeware modal owns input focus. Only the helper reads route JSON.
local browser = { active = false }
local sequence = 0
local miles, feet = 1609.344, 0.3048

local function request(action)
	browser.pendingSave = action:match("^save (.+)$")
	if action ~= "browse" then browser.savedName = nil end
	sequence = sequence + 1
	local token = os.date("%Y%m%d%H%M%S") .. tostring(sequence)
	local file = io.open("selector-request.txt", "w")
	if not file then
		browser.message = "Route helper folder unavailable"
		return
	end
	local written = file:write(token .. " " .. action .. "\n")
	local closed = file:close()
	if not written or not closed then
		browser.message = "Request failed - refresh"
		return
	end
	browser.token, browser.age, browser.poll = token, 0, 0
	if browser.pendingSave then
		browser.message = "Saving route..."
	elseif browser.savedName then
		browser.message = "Saved " .. browser.savedName .. "   /   Refreshing routes..."
	else
		browser.message = action == "browse" and "Reading route library..." or "Waiting for route confirmation..."
	end
end

local function decode(row)
	local fields = {}
	for field in row:gmatch("[^\t]+") do fields[#fields + 1] = field end
	local laps = fields[#fields] and fields[#fields]:match("^laps=(%a+)$")
	if laps then table.remove(fields) end
	local route = { laps = laps, name = fields[1], key = fields[2], distance = tonumber(fields[3]),
		gain = tonumber(fields[4]), samples = {}, peak = 1 }
	if not route.distance or route.distance <= 0 or not route.gain or #fields < 6 then return end
	for i = 5, #fields do
		local d, z, x, y = fields[i]:match("^([%d.]+),([%d.%-]+),([%d.%-]+),([%d.%-]+)$")
		local sample = {d=tonumber(d), z=tonumber(z), x=tonumber(x), y=tonumber(y)}
		if not sample.d or not sample.z or not sample.x or not sample.y then return end
		local p = route.samples
		if #p > 0 and sample.d <= p[#p].d then return end
		p[#p+1] = sample
		if sample.z > p[route.peak].z then route.peak = #p end
	end
	return route
end

local function readReply()
	local file = io.open("selector-response.txt", "r")
	if not file then return end
	local header = file:read("*l") or ""
	local token, kind, detail = header:match("^(%d+) (%a+) (.*)$")
	if token ~= browser.token then file:close() return end
	browser.token = nil
	if kind == "ride" or kind == "capture" then
		local rows = {}
		for line in file:lines() do
			local route = decode(line)
			if route then rows[#rows+1] = route end
		end
		browser.rows, browser.mode = rows, kind
		browser.index, browser.dirty = 1, true
		if #rows ~= tonumber(detail) then
			browser.message = "Incomplete library - refresh"
			browser.rows = {}
		elseif browser.savedName then
			browser.message = "Saved " .. browser.savedName .. " but missing from preview   /   R or Y to refresh"
			for i, row in ipairs(rows) do
				if row.name == browser.savedName then
					browser.index = i
					browser.message = "Saved " .. row.name .. "   /   Preview only"
					break
				end
			end
		elseif #rows == 0 then
			browser.message = "No valid courses found. Save a route and refresh."
		else
			browser.message = "Preview only   /   Route trial stays off"
		end
	elseif kind == "saved" and browser.pendingSave then
		file:close()
		browser.savedName = browser.pendingSave .. ".json"
		request("browse")
		return
	elseif kind == "ok" then
		local selected, mode = detail:match("^(.-) / Infinite laps (%u+)$")
		if selected and browser.rows[browser.index] and browser.rows[browser.index].name == selected then
			browser.rows[browser.index].laps = mode:lower()
		end
		browser.message = (browser.mode == "ride" and "Loaded  /  " or "Validated in capture only  /  ") .. detail
	else
		browser.message = detail or "Route helper error"
	end
	file:close()
end

local function segment(view, ax, ay, bx, by)
	local dx, dy = bx - ax, by - ay
	local length = math.sqrt(dx*dx + dy*dy)
	if length > 0.01 then view:Segment(ax, ay, length, math.deg(math.atan2(dy, dx))) end
end

local function charts(view, route)
	local p = route.samples
	local low, high, left, right, bottom, top = 0, 0, 0, 0, 0, 0
	for _, a in ipairs(p) do
		low, high = math.min(low,a.z), math.max(high,a.z)
		left, right = math.min(left,a.x), math.max(right,a.x)
		bottom, top = math.min(bottom,a.y), math.max(top,a.y)
	end
	local scale = 348 / math.max(right-left, top-bottom, 1)
	low = math.floor(low/3.048)*3.048
	high = math.max(low+3.048, math.ceil(high/3.048)*3.048)
	view:Label(520, 395, 25, "ROUTE TRACE    /    NORTH UP", 4)
	view:Label(1000, 395, 25, "ELEVATION FROM START    /    FT", 4)
	view:Box(520, 444, 434, 438, 5)
	view:Box(988, 444, 858, 438, 5)
	for i=0,4 do
		local x, y = 1070 + i*182, 466 + i*93.5
		view:Box(1070,y,728,1,6)
		view:Box(x,466,1,374,6)
		view:Label(996,y-13,23,string.format("%.0f",(high-(high-low)*i/4)/feet),4)
		view:Label(x-18,845,23,string.format("%.2f",route.distance*i/4/miles),4)
		view:Box(538+i*99,463,1,390,6)
		view:Box(538,463+i*97,396,1,6)
	end
	for i,a in ipairs(p) do
		a.mx, a.my = 737 + (a.x-(left+right)/2)*scale, 653 - (a.y-(bottom+top)/2)*scale
		a.px, a.py = 1070 + 728*a.d/route.distance, 840 - 374*(a.z-low)/(high-low)
		if i > 1 then
			local b = p[i-1]
			segment(view,b.mx,b.my,a.mx,a.my)
			segment(view,b.px,b.py,a.px,a.py)
		end
	end
	view:Box(p[1].mx-5,p[1].my-5,10,10,3)
	view:Box(p[#p].mx-5,p[#p].my-5,10,10,1)
	view:Label(540,849,21,"WHITE  START     /     RED  FINISH",4)
	view:AddCursor()
	browser.cursor = p[route.peak].d
end

local function inspect(view, route)
	local p, d = route.samples, browser.cursor
	local i = 2
	while i < #p and p[i].d < d do i = i+1 end
	local a,b = p[i-1],p[i]
	local fraction = (d-a.d)/(b.d-a.d)
	local function value(key) return a[key]+fraction*(b[key]-a[key]) end
	view:Inspect(value("mx"),value("my"),value("px"),value("py"),
		string.format("%.2f MI   /   %+.0f FT FROM START",d/miles,value("z")/feet))
end

local function title(name, limit)
	local stem = name:gsub("%.json$", ""):upper()
	return #stem > limit and stem:sub(1,limit-3) .. "..." or stem
end

local alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -"

local function render(view)
	view:ResetPage()
	view:Label(70,48,48,"CYBERCYCLE    //    ROUTE LIBRARY",1)
	view:Label(1500,62,26,browser.mode == "ride" and "PARKED    /    FULL RIDE" or "PARKED    /    CAPTURE ONLY",2)
	view:Box(70,116,1776,3,1)
	local saving = browser.index == 0
	view:Box(70,130,408,62,saving and 1 or 7)
	view:Label(87,143,24,"+ SAVE ROUTE FROM LATEST CAPTURE",saving and 0 or 3)
	local first = math.max(1,math.min(browser.index-3,#browser.rows-6))
	for i=first,math.min(first+6,#browser.rows) do
		local row, y = browser.rows[i], 202 + (i-first)*96
		local focus = i == browser.index
		view:Box(70,y,408,88,focus and 1 or 7)
		view:Label(87,y+6,29,title(row.name,23),focus and 0 or 3)
		view:Label(87,y+46,23,string.format("%.2f MI    +%.0f FT",row.distance/miles,row.gain/feet),focus and 0 or 4)
	end
	local route = browser.rows[browser.index]
	if saving then
		view:Label(520,160,44,"SAVE ROUTE FROM LATEST CAPTURE",3)
		view:Label(520,248,26,"Latest valid capture segment   /   Saved locally in exports   /   Current route stays selected",4)
		view:Label(520,350,26,"ROUTE NAME",1)
		view:Label(520,404,40,browser.draft .. (browser.confirm and ".json" or "_"),3)
		view:Label(520,506,25,"Type a name. Spaces become hyphens. Backspace deletes. Up to 40 characters.",4)
		view:Label(520,562,25,"LEFT / RIGHT   [ " .. alphabet:sub(browser.letter,browser.letter) .. " ]     A   Add     LB   Delete     Y   Review",4)
	elseif route then
		view:Label(520,139,53,title(route.name,39),3)
		view:Label(520,227,25,"DISTANCE",4)
		view:Label(950,227,25,"ELEVATION GAIN",4)
		view:Label(1410,227,25,"HIGH POINT FROM START",4)
		view:Label(520,253,48,string.format("%.2f mi",route.distance/miles),2)
		view:Label(950,253,48,string.format("%.0f ft",route.gain/feet),2)
		view:Label(1410,253,48,string.format("%+.0f ft",route.samples[route.peak].z/feet),2)
		view:Label(520,333,31,"ROUTE INSPECTION",1)
		charts(view,route)
		inspect(view,route)
	else
		view:Label(520,272,42,"ROUTE PREVIEW",3)
		view:Label(520,345,29,"Start Capture only or Full ride, then press Y / R to refresh.",4)
	end
	view:Box(70,960,1776,2,1)
	if saving then
		view:Label(70,985,25,"ESC / B    CANCEL",4)
		view:Label(1450,989,29,browser.confirm and "A / ENTER   SAVE" or "Y / ENTER   REVIEW",2)
	else
		view:Label(70,985,25,"UP / DOWN   ROUTE     LEFT / RIGHT   PROFILE     LB / RB   SKIP     Y / R   REFRESH     B   BACK",4)
		view:Box(1450,979,396,62,2)
		view:Label(1470,989,29,browser.mode == "ride" and "A   /   LOAD ROUTE" or "A   /   VALIDATE ROUTE",0)
	end
	browser.lastStatus = nil
	browser.dirty = false
end

local function open()
	browser.savedName = nil
	browser.rows, browser.index, browser.dirty = {}, 1, true
	browser.active, browser.confirm, browser.laps = true, false, nil
	browser.tap = 0
	browser.mode, browser.token = nil, nil
	request("browse")
end

local function editRoute(view, command)
	if command == "back" or command == "down" then
		view:SetNameInput(false)
		browser.index, browser.confirm = 1, false
		browser.message = "Route save cancelled"
	elseif browser.confirm then
		if command ~= "done" and command ~= "accept" then return end
		view:SetNameInput(false)
		browser.index, browser.confirm = 1, false
		request("save " .. browser.draft)
	elseif command == "done" or command == "refresh" then
		if browser.draft == "" then
			browser.message = "Enter a route name first"
		else
			browser.confirm = true
			browser.message = "Save " .. browser.draft .. ".json?    ENTER / A   SAVE     ESC / B   CANCEL"
		end
	elseif command == "left" or command == "right" then
		browser.letter = (browser.letter-1+(command=="left" and -1 or 1))%#alphabet+1
	elseif command == "prev" then
		browser.draft = browser.draft:sub(1,-2)
	else
		local char = command:match("^upper:(.)$") or (command:match("^type:(.)$") or ""):lower()
		if command == "accept" then char = alphabet:sub(browser.letter,browser.letter) end
		if char == " " then char = "-" end
		if #browser.draft < 40 and char:match("^[A-Za-z0-9_-]$") then
			browser.draft = browser.draft .. char
			browser.message = "Enter to review   /   Esc to cancel"
		end
	end
	browser.dirty = true
end

local function lapPrompt(row)
	browser.message = title(row.name,28) .. "    /    Infinite laps: " .. browser.laps:upper() .. "    /    LEFT / RIGHT   CHANGE     A / ENTER   LOAD     B   BACK"
end

local function handle(view, command)
	if browser.index == 0 then
		if command ~= "" then editRoute(view, command) end
		return
	end
	local row = browser.rows[browser.index]
	if browser.confirm and browser.laps then
		if command == "left" or command == "right" then
			browser.laps = browser.laps == "on" and "off" or "on"
			lapPrompt(row)
		elseif command == "accept" then
			local action = browser.laps == "on" and "repeat " or "once "
			browser.confirm, browser.laps = false, nil
			request(action .. row.key .. " " .. row.name)
		elseif command == "back" then
			browser.confirm, browser.laps = false, nil
			browser.message = "Selection cancelled"
		end
		return
	end
	if command == "back" then
		view:Close()
		browser.active = false
		return
	end
	if browser.token then return end
	if command == "refresh" then open() return end
	if command == "up" and browser.index == 1 and browser.mode and not browser.confirm then
		view:SetNameInput(true)
		browser.index, browser.draft, browser.letter = 0, "", 1
		browser.dirty, browser.confirm = true, false
		browser.message = "Enter to review   /   Esc to cancel"
		return
	end
	if not row or command == "" then return end
	if command == "accept" then
		if browser.confirm then
			browser.confirm = false
			request("select " .. row.key .. " " .. row.name)
		else
			browser.confirm = true
			if browser.mode == "ride" and row.laps then
				browser.laps = row.laps
				lapPrompt(row)
				return
			end
			local verb = browser.mode == "ride" and "Replace the parked route with " or "Validate for capture only: "
			browser.message = verb .. title(row.name,39) .. "?    A / ENTER   CONFIRM     B   BACK"
		end
		return
	end
	if browser.confirm then
		browser.confirm = false
		browser.message = "Selection cancelled"
	end
	if command == "up" or command == "down" then
		browser.index = (browser.index - 1 + (command=="up" and -1 or 1)) % #browser.rows + 1
		browser.dirty = true
		browser.message = "Preview only   /   Route trial stays off"
	else
		local steps = {left=-1,right=1,prev=-10,next=10}
		if steps[command] then
			browser.cursor = math.max(0,math.min(row.distance,browser.cursor + row.distance*steps[command]/100))
			inspect(view,row)
		end
	end
end

-- Ride pages share the parked library popup and its topmost input gate.
local function resetRide()
	browser.choice, browser.letter, browser.name, browser.original = 1, 1, "", nil
	browser.question, browser.waiting, browser.note = nil, nil, nil
	browser.list, browser.selected, browser.lastStatus = nil, nil, nil
	browser.dirty = true
end

local function history()
	resetRide()
	browser.list = {}
	local file = io.open("history.txt", "r")
	if not file then browser.note = "Start the ride helper and reopen History" return end
	for row in file:lines() do
		local key, label = row:match("^(%x+) (.+)$")
		if key then table.insert(browser.list, {key=key,label=label}) end
	end
	file:close()
end

local function submit(path, value)
	local pending = io.open(path, "r")
	if pending then pending:close() return "Request pending. Check the helper." end
	local file = io.open(path, "w")
	if not file then return "Cannot open request file. Check permissions." end
	local written = file:write(value .. "\n")
	local closed = file:close()
	if not written or not closed then return "Cannot write request. Check History." end
	browser.waiting = 0
	return "Waiting for helper..."
end

local function historyRequest(key, action)
	sequence = sequence + 1
	local token = os.date("%Y%m%d%H%M%S") .. tostring(sequence)
	browser.reply = key .. "-" .. token .. " "
	browser.old = nil
	return submit("history-job.txt", key .. " " .. action .. " " .. token .. "!")
end

local function ridePage(view, command, dt)
	local row = browser.finish or ""
	if browser.current ~= row and not browser.list then
		local sameRide = browser.current and browser.current:match("^ready ([%w%-]+) ") == row:match("^ready ([%w%-]+) ")
		local draft = browser.name
		browser.current = row
		resetRide()
		if sameRide and row:match("^ready ") then browser.name = draft end
	end
	local state, key, text = row:match("^(%a+) ([%w%-]+) (.+)$")
	local selected = browser.selected
	if selected then
		key, state, text = selected.key, "history", selected.label
		local file = io.open("history-result.txt", "r")
		if file then
			local result = file:read("*l")
			file:close()
			if result and result ~= browser.old and browser.reply and result:sub(1,#browser.reply) == browser.reply then
				browser.old = result
				browser.note = result:sub(#browser.reply+1):gsub(" | [A-Za-z]:.*","")
				browser.question = nil
				if not browser.note:find("Saving and checking") and not browser.note:find("Uploading to Tudo") then
					browser.waiting = nil
				end
				browser.dirty = true
			end
		end
	end
	local choices = {}
	local function option(label, action)
		table.insert(choices, {label=label,action=action})
	end
	if browser.list and not selected then
		choices = browser.list
	elseif state == "ready" and not selected then
		option("Save locally and export FIT","local")
		option("Save FIT and upload to Tudo","upload")
		option("Ride name    /    Type or use controller","name")
	elseif state == "result" or selected then
		local status = browser.note or text
		if not selected or not (text:match("summary only$") or text:match("unreadable summary$") or
			status:find("Active ride") or status:find("Ride unavailable")) then
			if selected or status:find("Export failed") then
				option("Export / verify local FIT","local")
			end
			if not text:find("receipt mismatch") and not status:find("Export failed") and
				not status:find("Tudo uploaded") and not status:find("Uploading to Tudo") and
				not status:find("Saving and checking") and not status:find("Tudo confirmed") and
				not text:match("uploaded$") and not status:find("Receipt mismatch") then
				option("Upload to Tudo","upload")
			end
		end
	end
	if not browser.list then option("Ride History","history") end
	if browser.list and not selected then text = "" end
	local count = #choices
	browser.choice = math.min(browser.choice,math.max(1,count))
	local item = choices[browser.choice]
	if not selected and state == "result" and (text:find("Saving and checking") or text:find("Uploading to Tudo")) then
		browser.ageSave = (browser.ageSave or 0) + dt
		if browser.ageSave > 60 then browser.note = "No update. Restart helper and check History before retry." end
	else browser.ageSave = 0 end
	if browser.waiting then
		browser.waiting = browser.waiting + dt
		if browser.waiting > 60 then
			browser.note = "No update. Check helper and History before retry."
			browser.waiting = nil
		end
	end
	local naming = item and item.action == "name" and not browser.waiting
	if naming and (command == "done" or command == "back") then
		if command == "back" then browser.name = browser.original or "" end
		browser.choice, browser.note, browser.dirty = 1, nil, true
		command = ""
	end
	if command == "back" then
		if browser.question then browser.question = nil
		elseif selected then history()
		elseif browser.list then resetRide()
		else view:Close() browser.active = false return end
	elseif not browser.waiting and command ~= "" then
		browser.dirty = true
		if browser.question and command == "accept" and item and browser.question == item.action then
			local action = browser.question
			browser.question = nil
			if selected then
				browser.note = historyRequest(key,action)
			elseif state == "ready" then
				browser.note = submit("save-fit.txt","@" .. key .. " " .. action .. " " .. browser.name .. "!")
			else
				browser.note = submit("finish-job.txt",key .. " " .. action .. "!")
			end
		elseif browser.question then browser.question = nil
		elseif count > 0 and (command == "up" or command == "down") then
			browser.choice = (browser.choice-1+(command=="up" and -1 or 1))%count+1
		elseif item and item.key and command == "accept" then
			browser.selected, browser.choice = item, 1
			browser.note = historyRequest(item.key,"view")
		elseif item and item.action == "name" then
			if command == "left" or command == "right" then
				browser.letter = (browser.letter-1+(command=="left" and -1 or 1))%#alphabet+1
				browser.note = nil
			elseif command == "prev" then
				browser.name, browser.note = browser.name:sub(1,-2), nil
			else
				local char = command:match("^upper:(.)$") or (command:match("^type:(.)$") or ""):lower()
				if command == "accept" then char = alphabet:sub(browser.letter,browser.letter) end
				if char ~= "" then
					if #browser.name >= 40 then browser.note = "40 characters maximum. Backspace or LB deletes."
					elseif not char:match("^[A-Za-z0-9 -]$") then browser.note = "Use letters, digits, spaces or hyphens."
					elseif browser.name == "" and not char:match("%w") then browser.note = "Start with a letter or number."
					else browser.name, browser.note = browser.name .. char, nil end
				end
			end
		elseif command == "accept" and item then
			if item.action == "history" then history()
			else browser.question = item.action end
		end
	end
	local editing = choices[browser.choice] and choices[browser.choice].action == "name" and not browser.waiting
	if editing and browser.original == nil then browser.original = browser.name end
	if not editing then browser.original = nil end
	if browser.dirty then
		-- CET can reload Lua before the new input script is available.
		local ok = pcall(function() view:SetNameInput(editing == true) end)
		if editing and not ok then browser.note = "Restart the game with updated route scripts for typing." end
		view:ResetPage()
		view:Label(70,48,48,"CYBERCYCLE    //    " .. (browser.list and "RIDE HISTORY" or "SAVE RIDE"),1)
		view:Box(70,116,1776,3,1)
		if not browser.list or selected then
			view:Label(70,150,30,key or "No current ride",4)
			local description = (text or ""):gsub(" | [A-Za-z]:.*","")
			local name = (text or ""):match(" | Ride: (.+)$")
			if name then description = name .. "  /  " .. description:gsub(" | Ride: .*","") end
			view:Label(70,215,32,title(description,86),3)
			view:Label(70,270,29,description:sub(87,180),2)
			if state == "ready" and not selected then
				view:Label(70,337,40,browser.name == "" and "Default: " .. key or browser.name .. "_",2)
				if editing then
					view:Label(70,395,24,"TYPE   Ride name     SHIFT   Uppercase     BACKSPACE   Delete     ENTER   Accept     ESC   Cancel",4)
				end
				view:Label(70,435,26,"LEFT / RIGHT   Character [ " .. alphabet:sub(browser.letter,browser.letter) .. " ]     A   Add     LB   Delete     Blank uses default",4)
			end
		end
		local first = math.max(1,browser.choice-4)
		for i=first,math.min(count,first+4) do
			local y = (browser.list and not selected and 155 or 500)+(i-first)*75
			local focus = i == browser.choice
			view:Box(70,y,1776,68,focus and 1 or 7)
			view:Label(90,y+9,28,title(choices[i].label,98),focus and 0 or 3)
		end
		view:Box(70,960,1776,2,1)
		view:Label(70,987,27,"UP / DOWN    SELECT      A    CHOOSE      B    BACK",4)
		browser.dirty = false
		browser.lastStatus = nil
	end
	local hint = "Parked    /    Local ride library"
	if editing then hint = "Start with a letter or number. Up to 40 letters, digits, spaces or hyphens. Blank uses default." end
	if browser.list and not selected and #browser.list == 0 then hint = "No rides found. Reopen after list refresh." end
	browser.message = title(browser.note or hint,96)
	if browser.question then
		local prompt = browser.question == "upload" and "Send FIT to Tudo? Check Tudo first if uncertain." or "Save FIT locally?"
		if selected and (text:find("interrupted") or text:find("reconstructed")) then
			prompt = browser.question == "upload" and "Recover samples and upload to Tudo?" or "Recover complete samples locally?"
		end
		browser.message = prompt .. "    A   CONFIRM    B   CANCEL"
	end
end

local function tick(dt, parked, notify)
	local player = Game.GetPlayer()
	local system = player and player:CyberCycleLibrary()
	if not system then browser.active = false return end
	local command = system:TakeCommand()
	-- Clicking both sticks is already Photo Mode. Use two rear-view taps
	-- on the parked vehicle, never the on-foot melee binding.
	browser.tap = math.max(0, (browser.tap or 0) - dt)
	if command == "rideStick" and Game.GetMountedVehicle(player) then
		if (browser.rideTap or 0) > 0 then
			command, browser.rideTap = "rides", 0
		else browser.rideTap = 0.45 end
	end
	browser.rideTap = math.max(0,(browser.rideTap or 0)-dt)
	if command == "stick" and Game.GetMountedVehicle(player) then
		if browser.tap > 0 then
			command = "open"
			browser.tap = 0
		elseif parked() then
			browser.tap = 0.45
		end
	end
	if not system:Visible() then
		browser.active = false
		local complete = browser.finish and browser.finish:match("^ready [%w%-]+ Route complete")
		if complete and browser.prompted ~= browser.finish and parked(true) then
			command = "rides"
		end
		if command == "open" or command == "rides" then
			if player:CyberCycleInMenu() then return end
			browser.saving = command == "rides"
			if parked(browser.saving) then
				if complete then browser.prompted = browser.finish end
				system:Present() else notify("Stop and end capture or trial first") end
		end
		return
	end
	local view = system:View()
	if not parked(browser.saving) then
		view:Close()
		browser.active = false
		return
	end
	if browser.saving then
		if not browser.active then
			browser.active, browser.token = true, nil
			resetRide()
		end
		ridePage(view,view:Topmost() and command or "",dt)
	elseif not browser.active then open() end
	if browser.token then
		browser.age = browser.age + dt
		browser.poll = browser.poll - dt
		if browser.poll <= 0 then
			browser.poll = 0.12
			readReply()
		end
		if browser.token and browser.age > 6 then
			if browser.savedName then
				browser.message = "Route saved - refresh timed out. Press R or Y to retry refresh."
			elseif browser.pendingSave then
				browser.message = "No reply - refresh and check routes before retrying"
			else
				browser.message = "No reply - start the updated helper and refresh"
				browser.rows, browser.dirty = {}, true
			end
			browser.token = nil
		end
	end
	if not browser.saving and browser.dirty then render(view) end
	if not browser.saving and view:Topmost() then
		local held = system:HeldDirection()
		if browser.laps or command ~= "" or held == "" then
			browser.repeatDelay = 0.38
		else
			browser.repeatDelay = (browser.repeatDelay or 0.38) - dt
			if browser.repeatDelay <= 0 then
				browser.repeatDelay = 0.06
				command = held
			end
		end
		handle(view,command)
	end
	if browser.active and browser.lastStatus ~= browser.message then
		view:Status(browser.message)
		browser.lastStatus = browser.message
	end
end

function browser.update(dt, parked, notify)
	if browser.disabled then return end
	local ok, reason = pcall(tick, dt, parked, notify)
	if not ok then
		browser.disabled = true
		print("CyberCycle route selector: " .. tostring(reason))
		browser.close()
	end
end

function browser.close()
	pcall(function()
		local player = Game.GetPlayer()
		local system = player and player:CyberCycleLibrary()
		if system and system:Visible() then system:View():Close() end
	end)
	browser.active = false
end

return browser
