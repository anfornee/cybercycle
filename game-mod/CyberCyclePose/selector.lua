-- The Codeware modal owns input focus. Only the helper reads route JSON.
local browser = { active = false }
local sequence = 0
local miles, feet = 1609.344, 0.3048

local function request(action)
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
	browser.message = action == "browse" and "Reading route library..." or "Waiting for route confirmation..."
end

local function decode(row)
	local fields = {}
	for field in row:gmatch("[^\t]+") do fields[#fields + 1] = field end
	local route = { name = fields[1], key = fields[2], distance = tonumber(fields[3]),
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
		elseif #rows == 0 then
			browser.message = "No valid courses found. Save a route and refresh."
		else
			browser.message = "Preview only   /   Route trial stays off"
		end
	elseif kind == "ok" then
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

local function render(view)
	view:ResetPage()
	view:Label(70,48,48,"CYBERCYCLE    //    ROUTE LIBRARY",1)
	view:Label(1500,62,26,browser.mode == "ride" and "PARKED    /    FULL RIDE" or "PARKED    /    CAPTURE ONLY",2)
	view:Box(70,116,1776,3,1)
	view:Label(70,154,26,"SAVED ROUTES    /    " .. #browser.rows,4)
	local first = math.max(1,math.min(browser.index-3,#browser.rows-6))
	for i=first,math.min(first+6,#browser.rows) do
		local row, y = browser.rows[i], 202 + (i-first)*96
		local focus = i == browser.index
		view:Box(70,y,408,88,focus and 1 or 7)
		view:Label(87,y+6,29,title(row.name,23),focus and 0 or 3)
		view:Label(87,y+46,23,string.format("%.2f MI    +%.0f FT",row.distance/miles,row.gain/feet),focus and 0 or 4)
	end
	local route = browser.rows[browser.index]
	if route then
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
	view:Label(70,985,25,"UP / DOWN    ROUTE     LEFT / RIGHT    PROFILE     LB / RB    SKIP     Y    REFRESH     B    BACK",4)
	view:Box(1450,979,396,62,2)
	view:Label(1470,989,29,browser.mode == "ride" and "A   /   LOAD ROUTE" or "A   /   VALIDATE ROUTE",0)
	browser.lastStatus = nil
	browser.dirty = false
end

local function open()
	browser.rows, browser.index, browser.dirty = {}, 1, true
	browser.active, browser.confirm = true, false
	browser.tap = 0
	browser.mode, browser.token = nil, nil
	request("browse")
end

local function handle(view, command)
	local row = browser.rows[browser.index]
	if command == "back" then
		view:Close()
		browser.active = false
		return
	end
	if browser.token then return end
	if command == "refresh" then open() return end
	if not row or command == "" then return end
	if command == "accept" then
		if browser.confirm then
			browser.confirm = false
			request("select " .. row.key .. " " .. row.name)
		else
			browser.confirm = true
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

local function tick(dt, parked, notify)
	local player = Game.GetPlayer()
	local system = player and player:CyberCycleLibrary()
	if not system then browser.active = false return end
	local command = system:TakeCommand()
	-- Clicking both sticks is already Photo Mode. Use two rear-view taps
	-- on the parked vehicle, never the on-foot melee binding.
	browser.tap = math.max(0, (browser.tap or 0) - dt)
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
		if command == "open" then
			if player:CyberCycleInMenu() then return end
			if parked() then system:Present() else notify("Stop and end capture or trial first") end
		end
		return
	end
	local view = system:View()
	if not parked() then
		view:Close()
		browser.active = false
		return
	end
	if not browser.active then open() end
	if browser.token then
		browser.age = browser.age + dt
		browser.poll = browser.poll - dt
		if browser.poll <= 0 then
			browser.poll = 0.12
			readReply()
		end
		if browser.token and browser.age > 6 then
			browser.message = "No reply - start the updated helper and refresh"
			browser.token = nil
			browser.rows, browser.dirty = {}, true
		end
	end
	if browser.dirty then render(view) end
	if view:Topmost() then
		local held = system:HeldDirection()
		if command ~= "" or held == "" then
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
