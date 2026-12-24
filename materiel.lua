local system = {}

local function line(path)
    local file = io.open(path, 'r')
    if not file then return nil end
    local value = file:read('*l')
    file:close()
    return value
end

local function exists(path)
    local file = io.open(path, 'r')
    if not file then return false end
    file:close()
    return true
end

local function clean(value)
    local result = (value or ''):gsub('%z', ''):gsub('%c', ' '):match('^%s*(.-)%s*$')
    if result == '' then return nil end
    if not utf8.len(result) then result = result:gsub('[\128-\255]', '?') end
    return result
end

local placeholders = {
    ['default string'] = true, ['system product name'] = true, ['system manufacturer'] = true,
    ['system version'] = true, ['to be filled by o.e.m.'] = true, ['not specified'] = true,
    ['not applicable'] = true, ['unknown'] = true, ['none'] = true, ['n/a'] = true,
}

local function dmi(key)
    local value = clean(line('/sys/class/dmi/id/' .. key))
    return value and not placeholders[value:lower()] and value or nil
end

local function model_name()
    local name = dmi('product_name')
    local version = dmi('product_version')
    local vendor = dmi('sys_vendor')
    local vendor_key = (vendor or ''):lower()
    if vendor_key:match('^micro%-star') then vendor = 'MSI'
    elseif vendor_key:match('^asustek') then vendor = 'ASUS'
    elseif vendor_key:match('^dell') then vendor = 'Dell'
    elseif vendor_key:match('^hewlett%-packard') then vendor = 'HP'
    elseif vendor_key == 'lenovo' then vendor = 'Lenovo' end
    if version and (not name or (vendor and vendor:lower() == 'lenovo' and version:match('^Think'))) then
        name = version
    end
    if name and vendor and not name:lower():find(vendor:lower(), 1, true) then
        return vendor .. ' ' .. name
    end
    return name or clean(line('/proc/device-tree/model')) or vendor
        or clean(line('/proc/sys/kernel/hostname')) or 'Linux'
end

local function os_name()
    local file = io.open('/run/host/os-release', 'r') or io.open('/etc/os-release', 'r') or io.open('/usr/lib/os-release', 'r')
    if not file then return clean(line('/proc/sys/kernel/ostype')) or 'Linux' end
    local keys = {}
    for row in file:lines() do
        local key, value = row:match('^([A-Z_]+)=(.*)$')
        if key then
            value = value:gsub('^"(.*)"$', '%1'):gsub("^'(.*)'$", '%1')
            keys[key] = clean((value:gsub('\\([\\"$\x60])', '%1')))
        end
    end
    file:close()
    local name = keys.NAME or keys.PRETTY_NAME or keys.ID or 'Linux'
    if keys.NAME and keys.VERSION_ID then
        name = name:gsub(' GNU/Linux$', '') .. ' ' .. keys.VERSION_ID
    end
    return name
end

system.model = model_name()
system.distribution = os_name()

local batteries, adapters, sensors = {}, {}, {}
local next_scan = 0

local function number(path)
    return tonumber(line(path))
end

local function uptime()
    return tonumber((line('/proc/uptime') or ''):match('^%S+'))
end

local storage, next_storage_scan = nil, 0

function system.storage()
    local now = uptime() or os.time()
    if now < next_storage_scan then return storage end
    next_storage_scan = now + 10
    local input = io.popen('LC_ALL=C df --local --block-size=1 --output=size,used,avail,source 2>/dev/null', 'r')
    if not input then
        storage = nil
        return nil
    end

    local total, used, available = 0, 0, 0
    local seen = {}
    for row in input:lines() do
        local size, occupied, free, device = row:match('^%s*(%d+)%s+(%d+)%s+(-?%d+)%s+(/dev/.+)$')
        if device and not seen[device] and not device:match('^/dev/loop%d+')
            and not device:match('^/dev/z?ram%d+') then
            seen[device] = true
            total = total + tonumber(size)
            used = used + tonumber(occupied)
            available = available + math.max(0, tonumber(free))
        end
    end
    input:close()
    storage = total > 0 and {total = total, available = available, percent = 100 * used / total} or nil
    return storage
end

local amd_drivers = {k10temp = true, zenpower = true}

local function temperature_priority(driver, label, channel)
    if amd_drivers[driver] then
        if label == 'tdie' then return 5 end
        if label == 'tctl' or (label == '' and channel == 'temp1') then return 4, 'Tctl' end
        if label:match('^tccd%d+$') then return 3, 'CCD' end
        return nil
    end
    if driver == 'coretemp' and label:match('^package id') then return 5 end
    if driver == 'coretemp' or driver == 'k8temp' or driver == 'cpu_thermal'
        or label == 'cpu' or label:match('^cpu[%s_%-]*temp') then return 2 end
end

local function scan_hardware()
    local now = uptime() or os.time()
    if now < next_scan then return end
    next_scan = now + 20
    local entries = io.popen([[printf '%s\n' /sys/class/power_supply/* /sys/class/hwmon/*/temp*_input /sys/class/thermal/thermal_zone*]], 'r')
    if not entries then return end
    batteries, adapters, sensors = {}, {}, {}
    for path in entries:lines() do
        if path:match('^/sys/class/power_supply/') then
            local kind = line(path .. '/type')
            if kind == 'Battery' and line(path .. '/scope') ~= 'Device' then
                batteries[#batteries + 1] = path
            elseif kind and kind ~= 'Battery' and line(path .. '/scope') ~= 'Device' and exists(path .. '/online') then
                adapters[#adapters + 1] = path
            end
        elseif path:match('^/sys/class/hwmon/') and not path:find('*', 1, true) then
            local folder, prefix = path:match('^(.*)/(temp%d+)_input$')
            local driver = line(folder .. '/name')
            local label = (line(folder .. '/' .. prefix .. '_label') or ''):lower()
            local priority, kind = temperature_priority(driver, label, prefix)
            if priority then sensors[#sensors + 1] = {file = path, rank = priority, kind = kind} end
        elseif path:match('^/sys/class/thermal/') then
            local kind = (line(path .. '/type') or ''):lower()
            if kind == 'x86_pkg_temp' or kind:match('^cpu[%s_%-]?thermal$') or kind:match('^tcpu$')
                or kind == 'cpu' or kind == 'cpu_thermal_zone' then
                sensors[#sensors + 1] = {file = path .. '/temp', rank = 3}
            end
        end
    end
    entries:close()
end

function system.temperature()
    scan_hardware()
    local best, rank, kind = nil, 0, nil
    for _, sensor in ipairs(sensors) do
        local raw = number(sensor.file)
        if raw and raw >= -40000 and raw <= 150000 and sensor.rank >= rank then
            local value = raw / 1000
            if sensor.rank > rank or value > best then best, rank, kind = value, sensor.rank, sensor.kind end
        end
    end
    return best, kind
end

function system.power()
    scan_hardware()
    local plugged = false
    for _, adapter in ipairs(adapters) do
        if number(adapter .. '/online') == 1 then plugged = true end
    end

    local total, count, now, full, weighted_count = 0, 0, 0, 0, 0
    local charging, discharging, charged = false, false, 0
    local battery, present
    for _, path in ipairs(batteries) do
        if number(path .. '/present') ~= 0 then
            present = true
            local status = line(path .. '/status')
            local capacity = number(path .. '/capacity')
            local energy = number(path .. '/energy_now')
            local maximum = number(path .. '/energy_full')
            if not energy or not maximum or maximum <= 0 then
                local voltage = number(path .. '/voltage_min_design')
                local charge, limit = number(path .. '/charge_now'), number(path .. '/charge_full')
                if voltage and voltage > 0 and charge and limit and limit > 0 then
                    energy, maximum = charge * (voltage / 1e6), limit * (voltage / 1e6)
                end
            end
            if energy and maximum and maximum > 0 then
                now, full = now + energy, full + maximum
                weighted_count = weighted_count + 1
                capacity = capacity or 100 * energy / maximum
            end
            if capacity then
                count, total = count + 1, total + capacity
                battery = path:match('([^/]+)$')
                charging = charging or status == 'Charging'
                discharging = discharging or status == 'Discharging'
                if status == 'Full' then charged = charged + 1 end
            end
        end
    end
    if count == 0 then return {plugged = plugged, present = present} end
    local capacity = count > 1 and weighted_count == count and 100 * now / full or total / count
    local status
    if charging then status = 'Charging'
    elseif discharging then status = 'Discharging'
    elseif charged == count then status = 'Full'
    elseif plugged then status = 'Not charging' end

    return {
        capacity = math.floor(math.min(100, math.max(0, capacity)) + 0.5),
        battery = count == 1 and battery or nil,
        plugged = plugged or charging, status = status,
    }
end

local function default_routes(file, ipv6, routes)
    local input = io.open(file, 'r')
    if not input then return end
    for row in input:lines() do
        local columns = {}
        for field in row:gmatch('%S+') do columns[#columns + 1] = field end
        local iface, flags, metric
        if not ipv6 and columns[2] == '00000000' and columns[8] == '00000000' then
            iface, flags, metric = columns[1], tonumber(columns[4] or '', 16), tonumber(columns[7])
        elseif ipv6 and columns[1] == string.rep('0', 32) and columns[2] == '00' and columns[4] == '00' then
            iface, flags, metric = columns[10], tonumber(columns[9] or '', 16), tonumber(columns[6] or '', 16)
        end
        if iface and iface ~= 'lo' and flags and flags & 1 == 1 and metric then
            routes[iface] = math.min(routes[iface] or math.huge, metric)
        end
    end
    input:close()
end

local previous

function system.network()
    local input = io.open('/proc/net/dev', 'r')
    if not input then return nil end
    local routes = {}
    default_routes('/proc/net/route', false, routes)
    default_routes('/proc/net/ipv6_route', true, routes)
    local selected
    for row in input:lines() do
        local name, counters = row:match('^%s*([^%s:]+):%s*(.+)$')
        if name and name ~= 'lo' and name:match('^[%w_.@-]+$') then
            local path = '/sys/class/net/' .. name
            local state = line(path .. '/operstate')
            if state == 'up' or (state == 'unknown' and routes[name]) then
                local values = {}
                for counter in counters:gmatch('%d+') do values[#values + 1] = tonumber(counter) end
                local wifi = exists(path .. '/wireless') or exists(path .. '/phy80211')
                local wired = not wifi and exists(path .. '/device') and line(path .. '/type') == '1'
                local rank = routes[name] and 2 or ((wifi or wired) and 1 or 0)
                local metric = routes[name] or math.huge
                if not selected or rank > selected.rank or (rank == selected.rank and metric < selected.metric) then
                    selected = {name = name, wifi = wifi, wired = wired, rank = rank, metric = metric,
                        rx = values[1], tx = values[9]}
                end
            end
        end
    end
    input:close()
    if not selected then
        previous = nil
        return nil
    end

    selected.time = uptime()
    if previous and selected.name == previous.name and selected.time and previous.time
        and selected.rx and selected.tx and previous.rx and previous.tx then
        local elapsed = selected.time - previous.time
        if elapsed >= 0.2 then
            selected.down = math.max(0, (selected.rx - previous.rx) / elapsed)
            selected.up = math.max(0, (selected.tx - previous.tx) / elapsed)
        else
            return previous
        end
    end
    previous = selected
    return selected
end

conky_hardware = system
return system
