require 'cairo'
require 'cairo_xlib'

local hardware = conky_hardware
local width, height, left = 382, 700, 22
local right = width - left
local ink = {
    background = 0x111711, dial = 0x0E140E, halo = 0x283C23,
    edge = 0x485643, rule = 0x303C30, track = 0x334231,
    paper = 0xF2F5EB, muted = 0xAAB8A5, accent = 0xC8FB73,
    warm = 0xFFC980,
}
local function setting(name)
    return os.getenv('CONKY_ATELIER_' .. name)
end

local preview = setting('PREVIEW')
local face = setting('FACE') or 'dial'
local font = setting('FONT') or 'Cantarell'
local opacity = (tonumber(setting('OPACITY')) or 98) / 100
height = tonumber(setting('HEIGHT')) or height
local offsets = {}
for offset in (setting('OFFSETS') or '0,258,341,496,610'):gmatch('%-?%d+') do
    offsets[#offsets + 1] = tonumber(offset)
end

local function mix(a, b, amount)
    local result = 0
    for shift = 0, 16, 8 do
        local x, y = (a >> shift) & 255, (b >> shift) & 255
        result = result | (math.floor(x + (y - x) * amount) << shift)
    end
    return result
end

if setting('BACKGROUND') then
    ink.background = tonumber(setting('BACKGROUND'), 16)
    ink.accent = tonumber(setting('ACCENT'), 16)
    ink.paper = tonumber(setting('PAPER'), 16)
    ink.muted = mix(ink.background, ink.paper, 0.73)
    ink.edge = mix(ink.background, ink.accent, 0.35)
    ink.rule = mix(ink.background, ink.paper, 0.18)
    ink.track = mix(ink.background, ink.paper, 0.21)
    ink.dial = mix(ink.background, ink.paper, 0.03)
    ink.halo = mix(ink.background, ink.accent, 0.17)
    if face == 'day' then ink.warm = 0xAD2524 end
end

local locale = os.getenv('CONKY_ATELIER_LANGUAGE') or os.getenv('LANGUAGE')
if not locale or locale == '' then
    locale = os.getenv('LC_ALL') or os.getenv('LC_MESSAGES') or os.getenv('LANG') or 'en'
end
local french = locale:lower():match('^fr') ~= nil
local function caption(en, fr)
    return french and fr or en
end

local weekdays = not french and {'SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'} or {'DIM.', 'LUN.', 'MAR.', 'MER.', 'JEU.', 'VEN.', 'SAM.'}
local months = not french and {'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN',
                              'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'} or {'JANV.', 'FÉVR.', 'MARS', 'AVR.', 'MAI', 'JUIN',
                'JUIL.', 'AOÛT', 'SEPT.', 'OCT.', 'NOV.', 'DÉC.'}
local battery_states = {
    Charging = caption('Charging', 'En charge'), Discharging = caption('On battery', 'Sur batterie'),
    Full = caption('Fully charged', 'Chargée'), ['Not charging'] = caption('Charging paused', 'Charge en pause'),
}
local history, last_update = {}, nil
local power, network, temperature, temperature_kind, storage, refresh_interval
local max_samples = 26
local tau = 2 * math.pi
local extents = cairo_text_extents_t:create()
tolua.takeownership(extents)

local function rgba(rgb, alpha)
    return (rgb >> 16) / 255, (rgb >> 8 & 255) / 255, (rgb & 255) / 255, alpha or 1
end

local function color(cr, rgb, alpha)
    cairo_set_source_rgba(cr, rgba(rgb, alpha))
end

local function rect(cr, x, y, w, h, shade, alpha)
    color(cr, shade, alpha)
    cairo_rectangle(cr, x, y, w, h)
    cairo_fill(cr)
end

local function line(cr, x1, y1, x2, y2, shade, weight, alpha)
    color(cr, shade, alpha)
    cairo_set_line_width(cr, weight or 1)
    cairo_move_to(cr, x1, y1)
    cairo_line_to(cr, x2, y2)
    cairo_stroke(cr)
end

local function dot(cr, x, y, radius, shade, alpha)
    color(cr, shade, alpha)
    cairo_arc(cr, x, y, radius, 0, tau)
    cairo_fill(cr)
end

local function text(cr, value, x, y, options)
    cairo_select_font_face(cr, options.font or font, CAIRO_FONT_SLANT_NORMAL,
        options.bold and CAIRO_FONT_WEIGHT_BOLD or CAIRO_FONT_WEIGHT_NORMAL)
    cairo_set_font_size(cr, options.size)
    color(cr, options.color or ink.paper)

    local extra = options.tracking or 0
    if options.max_width then
        local candidate = value
        while candidate ~= '' do
            cairo_text_extents(cr, value, extents)
            if extents.x_advance + extra * (utf8.len(value) - 1) <= options.max_width then break end
            candidate = candidate:sub(1, utf8.offset(candidate, -1) - 1)
            value = candidate .. '…'
        end
    end
    if options.align then
        cairo_text_extents(cr, value, extents)
        local advance = extents.x_advance + extra * (utf8.len(value) - 1)
        x = x - advance * (options.align == 'center' and 0.5 or 1)
    end
    if extra == 0 then
        cairo_move_to(cr, x, y)
        cairo_show_text(cr, value)
        return
    end

    for _, code in utf8.codes(value) do
        local letter = utf8.char(code)
        cairo_move_to(cr, x, y)
        cairo_show_text(cr, letter)
        cairo_text_extents(cr, letter, extents)
        x = x + extents.x_advance + extra
    end
end

local function label(cr, value, x, y, align, shade, max_width)
    text(cr, value, x, y, {
        size = 10, font = 'DejaVu Sans Mono', tracking = 1.35,
        align = align, color = shade or ink.muted, max_width = max_width,
    })
end

local function divider(cr, y)
    line(cr, left, y + 0.5, right, y + 0.5, ink.rule)
end

local function frame(cr)
    -- Coins biseautés et halo localisé derrière le cadran.
    cairo_move_to(cr, 0.5, 0.5)
    cairo_line_to(cr, width - 27.5, 0.5)
    cairo_line_to(cr, width - 0.5, 27.5)
    cairo_line_to(cr, width - 0.5, height - 0.5)
    cairo_line_to(cr, 21.5, height - 0.5)
    cairo_line_to(cr, 0.5, height - 21.5)
    cairo_close_path(cr)
    color(cr, ink.background, opacity)
    cairo_fill_preserve(cr)

    local glow = cairo_pattern_create_radial(width / 2, 147, 26, width / 2, 147, 182)
    cairo_pattern_add_color_stop_rgba(glow, 0, rgba(ink.halo, 0.85 * opacity))
    cairo_pattern_add_color_stop_rgba(glow, 1, rgba(ink.halo, 0))
    cairo_set_source(cr, glow)
    cairo_fill_preserve(cr)
    cairo_pattern_destroy(glow)
    cairo_set_line_width(cr, 1)
    color(cr, ink.edge)
    cairo_stroke(cr)

    line(cr, 0.5, 0.5, 74.5, 0.5, ink.accent, 1, 0.75)
    line(cr, width - 0.5, height - 32.5, width - 0.5, height - 0.5, ink.accent, 1, 0.65)
    line(cr, width - 32.5, height - 0.5, width - 0.5, height - 0.5, ink.accent, 1, 0.65)
end

local function segments(cr, x, y, span, count, value, shade)
    if face == 'day' or face == 'orbit' then
        rect(cr, x, y, span, 5, ink.track)
        rect(cr, x, y, span * math.min(100, math.max(0, value or 0)) / 100, 5, shade)
        return
    end
    local gap = 3
    local segment = (span - (count - 1) * gap) / count
    local lit = math.min(100, math.max(0, value or 0)) * count / 100
    for i = 0, count - 1 do
        local start = x + i * (segment + gap)
        rect(cr, start, y, segment, 6, ink.track)
        local portion = math.min(1, lit - i)
        if portion > 0 then rect(cr, start, y, segment * portion, 6, shade) end
    end
end

local demo = {mem='5.2GiB', memmax='16GiB', memperc='33', ['wireless_link_qual_perc wlan0']='87'}
local function metric(expression)
    if preview then return demo[expression] or '' end
    return conky_parse('${' .. expression .. '}'):match('^%s*(.-)%s*$')
end

local function percent(value)
    return value and string.format('%.0f %%', value) or '—'
end

local function bytes(expression)
    return (metric(expression):gsub('(%d)([KMGTPE]?i?)B$', caption('%1 %2B', '%1 %2o')))
end

local function format_bytes(value, suffix)
    if not value then return '—' end
    local units = not french and {'B', 'KiB', 'MiB', 'GiB', 'TiB', 'PiB'} or {'o', 'Kio', 'Mio', 'Gio', 'Tio', 'Pio'}
    local unit = 1
    while value >= 1024 and unit < #units do
        value, unit = value / 1024, unit + 1
    end
    local format = unit > 1 and '%.1f %s' or '%.0f %s'
    return (string.format(format, value, units[unit] .. (suffix or '')):gsub('%.', caption('.', ',')))
end

local function draw_clock(cr)
    local now = preview and {hour=10, min=8, sec=38, day=3, wday=5, month=12, year=2026} or os.date('*t')
    local x, y = width / 2, 152
    label(cr, hardware.model, left, 29, nil, ink.paper, 190)
    label(cr, hardware.distribution, right, 29, 'right', ink.accent, 132)
    divider(cr, 44)

    local time = string.format('%02d:%02d', now.hour, now.min)
    local date = string.format('%s %d %s %d', weekdays[now.wday], now.day, months[now.month], now.year)
    if face == 'terminal' then
        text(cr, '> ' .. time, left, 87, {size=30, color=ink.accent, bold=true})
        label(cr, date, right, 81, 'right', ink.paper, 175)
        return
    elseif face == 'day' then
        dot(cr, 74, 105, 34, ink.accent)
        for i = 0, 11 do
            local angle = i * tau / 12
            local u, v = math.cos(angle), math.sin(angle)
            line(cr, 74 + u * 40, 105 + v * 40, 74 + u * 48, 105 + v * 48, ink.accent, 2)
        end
        text(cr, time, right, 116, {size=68, bold=true, align='right'})
        label(cr, date, right, 143, 'right', ink.accent)
        return
    elseif face == 'orbit' then
        for i, part in ipairs({now.sec/60, now.min/60, now.hour/24}) do
            local radius = 108 - i * 10
            cairo_set_line_width(cr, 4)
            color(cr, ink.track)
            cairo_arc(cr, x, y, radius, 0, tau)
            cairo_stroke(cr)
            color(cr, ink.accent, 1.15 - i * 0.17)
            cairo_arc(cr, x, y, radius, -tau/4, -tau/4 + tau * part)
            cairo_stroke(cr)
        end
        text(cr, time, x, 159, {align='center', size=40, bold=true})
        text(cr, date, x, 182, {align='center', size=11, color=ink.muted})
        return
    end

    -- Le cadran de 60 graduations suit les secondes de l'horloge.
    for grid_y = 64, 240, 11 do
        for grid_x = left, right, 13 do
            dot(cr, grid_x, grid_y, 0.65, ink.muted, 0.19)
        end
    end
    dot(cr, x, y, 91, ink.dial)
    local start = -math.pi / 2
    local finish = start + now.sec * tau / 60
    color(cr, ink.edge, 0.66)
    cairo_set_line_width(cr, 1)
    cairo_arc(cr, x, y, 97, 0, tau)
    cairo_stroke(cr)
    color(cr, ink.accent)
    cairo_set_line_width(cr, 1.4)
    cairo_arc(cr, x, y, 97, start, finish)
    cairo_stroke(cr)
    dot(cr, x + 97 * math.cos(finish), y + 97 * math.sin(finish), 2.7, ink.accent)

    for tick = 0, 59 do
        local angle = start + tick * tau / 60
        local major = tick % 5 == 0
        local inner = major and 78 or 84
        local shade = tick <= now.sec and ink.accent or ink.muted
        local alpha = major and 0.82 or 0.43
        line(cr, x + inner * math.cos(angle), y + inner * math.sin(angle),
            x + 89 * math.cos(angle), y + 89 * math.sin(angle), shade, major and 1.6 or 1, alpha)
    end
    line(cr, left, y + 0.5, x - 107, y + 0.5, ink.edge, 1, 0.65)
    line(cr, x + 107, y + 0.5, right, y + 0.5, ink.edge, 1, 0.65)

    if face == 'hands' then
        local function hand(part, length, weight, shade)
            local angle = start + tau * part
            line(cr, x, y, x + length*math.cos(angle), y + length*math.sin(angle), shade, weight)
        end
        hand((now.hour + now.min/60)/12, 45, 5, ink.paper)
        hand(now.min/60, 67, 3, ink.accent)
        hand(now.sec/60, 76, 1, ink.muted)
        dot(cr, x, y, 5, ink.accent)
        label(cr, time, x, 185, 'center', ink.paper)
        text(cr, date, x, 201, {align='center', size=10, color=ink.muted})
    else
        text(cr, time, x, 164, {align='center', size=48, bold=true})
        text(cr, date, x, 190, {align='center', size=11, color=ink.muted})
    end
end

local function battery_detail(power)
    local capacity, status = power.capacity, power.status
    if not capacity then
        return nil, power.present and caption('Charge unavailable', 'Charge indisponible') or caption('No battery detected', 'Aucune batterie détectée'), ink.muted
    end

    local shade = capacity <= 20 and not power.plugged and ink.warm or ink.accent
    local detail = battery_states[status] or (power.plugged and caption('AC power', 'Sur secteur') or caption('Status unavailable', 'État indisponible'))
    if power.battery and (status == 'Discharging' or status == 'Charging') then
        local hours, minutes, seconds = metric('battery_time ' .. power.battery):match('^(%d+)h (%d+)m (%d+)s$')
        if hours then
            hours, minutes, seconds = tonumber(hours), tonumber(minutes), tonumber(seconds)
            if hours > 0 then
                detail = string.format('%s · ≈ %d h %02d min', detail, hours, minutes)
            elseif minutes > 0 then
                detail = string.format('%s · ≈ %d min', detail, minutes)
            elseif seconds > 0 then
                detail = detail .. caption(' · less than 1 min', ' · moins de 1 min')
            end
        end
    end
    return capacity, detail, shade
end

local function draw_battery(cr)
    local capacity, detail, shade = battery_detail(power)
    divider(cr, 258)
    label(cr, caption('BATTERY', 'BATTERIE'), left, 280)
    text(cr, detail, left, 302, {size = 14, max_width = 220})
    text(cr, percent(capacity), right, 303, {size = 31, color = shade, align = 'right', bold = true})
    segments(cr, left, 317, right - left, 34, capacity, shade)
end

local function cpu_graph(cr, x, y, w, h)
    local scale = 25
    for _, sample in ipairs(history) do
        scale = math.max(scale, 25 * math.ceil(sample / 25))
    end

    for i = 0, 6 do
        local column = x + w * i / 6
        line(cr, column + 0.5, y, column + 0.5, y + h, ink.rule, 1, 0.52)
    end
    for i = 0, 2 do
        local row = y + h * i / 2
        line(cr, x, row + 0.5, x + w, row + 0.5, ink.rule)
    end
    text(cr, percent(scale), right, y + 3, {size = 10, color = ink.muted, align = 'right'})
    text(cr, '0 %', right, y + h + 3, {size = 10, color = ink.muted, align = 'right'})
    if #history == 0 then return end

    local step = w / (max_samples - 1)
    local first_x = x + w - (#history - 1) * step
    local last_y
    for i, sample in ipairs(history) do
        local column = first_x + (i - 1) * step
        last_y = y + h - sample / scale * h
        if i == 1 then cairo_move_to(cr, column, last_y)
        else cairo_line_to(cr, column, last_y) end
    end

    local trace = cairo_copy_path(cr)
    cairo_line_to(cr, x + w, y + h)
    cairo_line_to(cr, first_x, y + h)
    cairo_close_path(cr)
    local gradient = cairo_pattern_create_linear(0, y, 0, y + h)
    cairo_pattern_add_color_stop_rgba(gradient, 0, rgba(ink.accent, 0.37))
    cairo_pattern_add_color_stop_rgba(gradient, 1, rgba(ink.accent, 0.04))
    cairo_set_source(cr, gradient)
    cairo_fill(cr)
    cairo_pattern_destroy(gradient)

    cairo_append_path(cr, trace)
    cairo_path_destroy(trace)
    cairo_set_line_width(cr, 1.55)
    cairo_set_line_join(cr, CAIRO_LINE_JOIN_ROUND)
    color(cr, ink.accent)
    cairo_stroke(cr)
    dot(cr, x + w, last_y, 5, ink.accent, 0.18)
    dot(cr, x + w, last_y, 2.5, ink.accent)
end

local function draw_processor(cr, cpu)
    divider(cr, 341)
    label(cr, caption('PROCESSOR', 'PROCESSEUR'), left, 366)
    local temp_label = temperature_kind and ('TEMP. ' .. temperature_kind:upper()) or caption('TEMPERATURE', 'TEMPÉRATURE')
    label(cr, temp_label, right, 366, 'right')
    text(cr, percent(cpu), left, 400, {size = 32, bold = true, color = ink.accent})
    local temp_text = temperature and string.format('%.0f °C', temperature) or '—'
    text(cr, temp_text, right, 400, {size = 25, align = 'right', bold = true})
    cpu_graph(cr, left, 417, right - left - 35, 61)
end

local function draw_usage(cr, title, detail, value, x, span)
    label(cr, title, x, 521)
    text(cr, percent(value), x, 553, {size = 27, bold = true})
    segments(cr, x, 565, span, 13, value, ink.accent)
    text(cr, detail, x, 591, {size = font == 'DejaVu Sans Mono' and 9 or 12, color = ink.muted, max_width = span + 5})
end

local function draw_resources(cr)
    divider(cr, 496)
    line(cr, width / 2 + 0.5, 513, width / 2 + 0.5, 592, ink.rule)
    draw_usage(cr, caption('MEMORY', 'MÉMOIRE'), bytes('mem') .. ' / ' .. bytes('memmax'),
        tonumber(metric('memperc')), left, 150)
    local disk_detail = storage and (format_bytes(storage.available) .. caption(' free / ', ' libres / ') .. format_bytes(storage.total))
        or caption('Storage unavailable', 'Espace indisponible')
    draw_usage(cr, caption('SYSTEM DISK', 'DISQUE SYSTÈME'), disk_detail, storage and storage.percent, right - 150, 150)
end

local function draw_network(cr)
    divider(cr, 610)
    local title = network and (network.wifi and 'WI-FI' or network.wired and 'ETHERNET') or caption('NETWORK', 'RÉSEAU')
    label(cr, title, left, 633)
    local signal = network and network.wifi and tonumber(metric('wireless_link_qual_perc ' .. network.name))
    if signal and signal > 0 then
        signal = math.min(100, signal)
        text(cr, percent(signal), right - 29, 633, {size = 12, align = 'right', color = ink.muted})
        local bars = math.ceil(signal / 25)
        for i = 1, 4 do
            rect(cr, right - 24 + (i - 1) * 6, 634 - i * 3, 4, i * 3,
                i <= bars and ink.accent or ink.track)
        end
    else
        local detail = network and network.name or caption('Disconnected', 'Déconnecté')
        text(cr, detail, right, 633, {size = 12, align = 'right', color = ink.muted})
    end

    text(cr, caption('↓  Download', '↓  Réception'), left, 654, {size = 12, color = ink.muted})
    text(cr, caption('↑  Upload', '↑  Envoi'), right - 150, 654, {size = 12, color = ink.muted})
    text(cr, format_bytes(network and network.down, '/s'), left, 679, {size = 21, bold = true})
    text(cr, format_bytes(network and network.up, '/s'), right - 150, 679, {size = 21, bold = true})
end

local function paint(cr, cpu)
    frame(cr)
    local function section(index, original, draw)
        local y = offsets[index]
        if y and y >= 0 then
            cairo_save(cr)
            cairo_translate(cr, 0, y - original)
            draw(cr, cpu)
            cairo_restore(cr)
        end
    end
    section(1, 0, draw_clock)
    section(2, 258, draw_battery)
    section(3, 341, draw_processor)
    section(4, 496, draw_resources)
    section(5, 610, draw_network)
end

-- The editor runs only this packaged renderer, never an imported theme.
function conky_preview()
    hardware = {model='Conky Atelier', distribution='Debian 13'}
    power = {capacity=78, status='Discharging'}
    network = {name='wlan0', wifi=true, down=2380000, up=460000}
    storage = {total=512*2^30, available=312*2^30, percent=39}
    temperature = 46
    history = {8,12,10,12,16,14,19,30,27,17,14,12,10,16,23,18,14,16,31,37,29,25,19,18,21,24}
    local surface = cairo_image_surface_create(CAIRO_FORMAT_ARGB32, width, height)
    local cr = cairo_create(surface)
    paint(cr, 24)
    cairo_surface_write_to_png(surface, preview)
    cairo_destroy(cr)
    cairo_surface_destroy(surface)
end

function conky_draw_dashboard(scale, ac_interval, battery_interval)
    local window = conky_window
    if not window then return end

    local updates = tonumber(metric('updates'))
    local cpu = tonumber(metric('cpu'))
    if not power or updates ~= last_update then
        last_update = updates
        power = hardware.power()
        if offsets[5] >= 0 then network = hardware.network() end
        if offsets[4] >= 0 then storage = hardware.storage() end
        if offsets[3] >= 0 then temperature, temperature_kind = hardware.temperature() end
        local interval = tonumber(power.status == 'Discharging' and battery_interval or ac_interval)
        if interval and refresh_interval ~= interval then
            refresh_interval = interval
            conky_set_update_interval(interval)
        end
        if cpu then
            if #history >= max_samples then table.remove(history, 1) end
            history[#history + 1] = math.max(0, math.min(100, cpu))
        end
    end

    local surface = cairo_xlib_surface_create(window.display, window.drawable, window.visual,
        window.width, window.height)
    local cr = cairo_create(surface)
    local factor = tonumber(scale) or 1
    cairo_scale(cr, factor, factor)
    paint(cr, cpu)
    cairo_destroy(cr)
    cairo_surface_destroy(surface)
end
