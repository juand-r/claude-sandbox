-- life_lm.lua: watch the life-lm machine write its stories while Golly runs it.
--
--   1. Open machine.rle in Golly (File > Open Pattern) and leave it at generation 0.
--   2. Run this script (File > Run Script, or drag the file onto Golly's window).
--   Press Escape to stop. The text so far is kept in golly_text.txt next to machine.rle.
--
-- The script needs machine_data.lua (written by src/make_golly.py) in the same folder as machine.rle.
-- Tested with Golly 3.3 (Lua 5.3.5).
--
-- What it does. The pattern runs with HashLife in steps of 2^e generations (e from machine_data.lua). After
-- each step the script looks at the bus where it runs back past the units (the return path's SW leg) and
-- records, for every slot that is on that stretch of the bus, whether a glider is there. A slot is a 3 x 3
-- box whose contents must be either a glider in the expected phase or nothing; anything else stops the
-- script. Once all 2N data slots of a frame have been seen, the frame becomes a network state: in a frame
-- A unit j is on if slot X_j holds a glider, in a frame B if slot Y_j does, and exactly one of the two
-- must hold one. The script also computes the network itself, from the weights and thresholds in
-- machine_data.lua and the same starting states, and stops with an error at the first frame that differs.
-- Frame f belongs to computation ("story") c and network step k, with f = k L + 2 c + (0 for A, 1 for B).
-- Every K-th step of a story is read as a character: the majority over the R copies of each code bit.

local g = golly()
local OUTNAME = "golly_text.txt"

local path = g.getpath()
if path == "" then error("life_lm: open machine.rle first, then run this script", 0) end
local dir = path:match("^(.*[/\\])") or ""
local data_path = dir .. "machine_data.lua"
local probe_file = io.open(data_path, "r")
if probe_file == nil then
    error("life_lm: machine_data.lua must be in the same folder as the open pattern; looked for " .. data_path ..
          " (if Golly opened machine.rle from inside a zip file, unpack the folder first)", 0)
end
probe_file:close()
local D = dofile(data_path)
local out_path = dir .. OUTNAME

local N, R, K, L, NB, P, NG = D.N, D.R, D.K, D.L, D.NB, D.P, D.NG
local base, lane, x_lo, x_hi = D.base, D.lane, D.x_lo, D.x_hi

local function commas(n)
    local s = tostring(math.floor(n))
    while true do
        local t = s:gsub("^(-?%d+)(%d%d%d)", "%1,%2")
        if t == s then return s end
        s = t
    end
end

local function fail(msg)
    local f = io.open(out_path, "a")
    if f then
        f:write("\nFAILED: " .. msg .. "\n")
        f:close()
    end
    error("life_lm: " .. msg, 0)
end

local function cdiv(a, b) return -((-a) // b) end          -- ceil(a / b) for integers, b > 0

-- ------------------------------------------------------------------ the network, computed here
local plus, minus, theta = D.plus, D.minus, D.theta

local function net_step(x)
    local y = {}
    for i = 1, N do
        local s = 0
        for _, j in ipairs(plus[i]) do s = s + x[j] end
        for _, j in ipairs(minus[i]) do s = s - x[j] end
        y[i] = (s >= theta[i]) and 1 or 0
    end
    return y
end

local ref = {}                     -- ref[c][k]: state of story c (0-based) after k network steps
for c = 0, D.m - 1 do ref[c] = {[0] = D.boot[c + 1]} end

local function network_state(c, k)
    local t = ref[c]
    for i = #t + 1, k do t[i] = net_step(t[i - 1]) end
    return t[k]
end

local function char_of(x)
    local code = 0
    for b = 0, NB - 1 do
        local s = 0
        for j = 0, R - 1 do s = s + x[NB * j + b + 1] end
        if 2 * s > R then code = code | (1 << b) end
    end
    return D.symbol[code] or "#"
end

-- ------------------------------------------------------------------ the pattern
if tonumber(g.getgen()) ~= 0 then
    fail("the pattern is at generation " .. g.getgen() .. "; open machine.rle again and run the script at generation 0")
end
local r = g.getrect()
if #r == 0 then fail("the pattern is empty") end
if r[3] ~= D.bbox[3] or r[4] ~= D.bbox[4] or tonumber(g.getpop()) ~= D.population then
    fail(string.format("this is not the pattern machine_data.lua describes: %d x %d with %s cells, expected %d x %d with %d",
                       r[3], r[4], g.getpop(), D.bbox[3], D.bbox[4], D.population))
end
-- machine.rle has no position line, so Golly may put it anywhere: map our coordinates onto Golly's
local ox, oy = math.floor(r[1] - D.bbox[1]), math.floor(r[2] - D.bbox[2])

-- Is there a glider in phase p with its reference corner at (x, y)? true, false, or nil for anything else.
local function probe(x, y, p)
    local on, on_shape = 0, 0
    for _, c in ipairs(D.shapes[p + 1]) do         -- the 9 cells of the phase's 3 x 3 box
        if g.getcell(x + c[1] + ox, y + c[2] + oy) == 1 then
            on = on + 1
            if c[3] == 1 then on_shape = on_shape + 1 end
        end
    end
    if on == 0 then return false end
    if on == 5 and on_shape == 5 then return true end
    return nil
end

-- ------------------------------------------------------------------ the text
local n_chars = LIFE_LM_CHARS            -- a test can set this global; normally we ask
if n_chars == nil then
    n_chars = tonumber(g.getstring(string.format(
        "The machine writes %d stories at once. Each story gets one character every %s generations.\n" ..
        "How many characters should each story get?", D.m, commas(K * L * D.H)), "20", "life-lm"))
end
if n_chars == nil or n_chars < 1 then fail("need a whole number of characters, at least 1") end
n_chars = math.floor(n_chars)

local stories, written = {}, {}
for c = 1, D.m do stories[c], written[c] = "", 0 end
local checked = 0
local t_start = os.clock()

local function write_text(last_line)
    local f = io.open(out_path, "w")
    if not f then error("life_lm: cannot write " .. out_path, 0) end
    f:write("life-lm text read from Golly by life_lm.lua\n")
    f:write(string.format("model %s: %d units, %d network step(s) per character\n", D.model, N, K))
    local secs = os.clock() - t_start
    f:write(string.format("generation %s after %.0f s: %d frames read from the bus, every one equal to the network computed " ..
                          "by the script\n", g.getgen(","), secs, checked))
    f:write("Each story starts with its prompt in brackets (given); the rest is the machine's. \\n is a newline.\n\n")
    for c = 1, D.m do
        f:write(string.format("%d. [%s]%s\n", c, D.prompts[c]:gsub("\n", "\\n"), (stories[c]:gsub("\n", "\\n"))))
    end
    if last_line then f:write("\n" .. last_line .. "\n") end
    f:close()
end

local function status(c)
    local secs = os.clock() - t_start
    local rate = secs > 0 and tonumber(g.getgen()) / secs or 0
    local tail = (D.prompts[c] .. stories[c]):gsub("\n", " / ")
    if #tail > 70 then tail = "..." .. tail:sub(-67) end
    g.show(string.format("gen %s (%s gen/s), %d frames checked | story %d: %s",
                         g.getgen(","), commas(rate), checked, c, tail))
end

-- ------------------------------------------------------------------ reading the bus
local frames = {}                -- frames[f] = {n = data slots seen, s = {[slot] = true/false}}
local next_f = nil               -- the next frame to decode; frames are decoded in order
local last_story = 1

local function decode(f)
    local k, rr = f // L, f % L
    local c, half = rr // 2, rr % 2
    local s = frames[f].s
    local x = {}
    for j = 1, N do
        local hx, hy = s[D.X[j]], s[D.Y[j]]
        if hx == hy then
            fail(string.format("frame %d: unit %d has %s in both of its slots", f, j - 1, hx and "a glider" or "no glider"))
        end
        if half == 1 then hx = not hx end
        x[j] = hx and 1 or 0
    end
    local want = network_state(c, k)
    for i = 1, N do
        if x[i] ~= want[i] then
            fail(string.format("frame %d (story %d, step %d, frame %s) differs from the network: unit %d is %d, the network says %d",
                               f, c + 1, k, half == 0 and "A" or "B", i - 1, x[i], want[i]))
        end
    end
    checked = checked + 1
    if half == 0 and k > 0 and k % K == 0 then
        stories[c + 1] = stories[c + 1] .. char_of(x)
        written[c + 1] = written[c + 1] + 1
        last_story = c + 1
        write_text()
    end
end

local function look(t)
    local lo = cdiv(t + 4 * x_lo - 3 - base, P)
    local hi = (t + 4 * x_hi - base) // P
    if next_f == nil then next_f = cdiv(lo, NG) end     -- earlier frames had partly left the leg already
    for idx = math.max(lo, next_f * NG), hi do
        local tau = base + idx * P
        local p = (t - tau) % 4
        local x = -((t - tau - p) // 4)                  -- the SW leg: dx = -1, dy = +1
        local y = lane - x
        local on = probe(x, y, p)
        local f, q = idx // NG, idx % NG
        if on == nil then
            fail(string.format("frame %d slot %d: unexpected cells near (%d, %d) in Golly's coordinates, where the bus " ..
                               "should hold a glider or nothing", f, q, x + ox, y + oy))
        end
        if q >= 2 * N then
            if on then fail(string.format("frame %d: a glider in guard slot %d", f, q)) end
        else
            local fr = frames[f]
            if fr == nil then
                fr = {n = 0, s = {}}
                frames[f] = fr
            end
            local old = fr.s[q]
            if old == nil then
                fr.s[q] = on
                fr.n = fr.n + 1
            elseif old ~= on then
                fail(string.format("frame %d slot %d changed between two looks", f, q))
            end
        end
    end
    while frames[next_f] ~= nil and frames[next_f].n == 2 * N do
        decode(next_f)
        frames[next_f] = nil
        next_f = next_f + 1
    end
    -- slots below lo have left the leg; if the next frame still lacks one of them, it was never seen
    if next_f * NG + 2 * N - 1 < lo then fail(string.format("frame %d: a slot left the leg unseen", next_f)) end
end

g.setalgo("HashLife")
g.setbase(2)
g.setstep(D.sample_exp)                   -- after setalgo, which resets the step
local DT = 1 << D.sample_exp

write_text()
local gen = 0
look(D.t_snap)
while written[D.m] < n_chars do
    g.step()
    gen = gen + DT
    if tonumber(g.getgen()) ~= gen then
        fail("Golly is at generation " .. g.getgen() .. ", the script expected " .. gen)
    end
    if g.empty() then fail("the pattern died") end
    look(D.t_snap + gen)
    write_text()
    status(last_story)
    g.update()
end
write_text(string.format("DONE: %d characters per story, %s generations, %d frames checked, %.0f s",
                         n_chars, g.getgen(","), checked, os.clock() - t_start))
status(last_story)
if LIFE_LM_CHARS == nil then             -- asked interactively, so show the result
    local lines = {}
    for c = 1, D.m do lines[c] = string.format("%d. [%s]%s", c, D.prompts[c], stories[c]) end
    g.note(string.format("%d characters per story, %s generations, %d frames checked, all equal to the network.\n\n%s",
                         n_chars, g.getgen(","), checked, table.concat(lines, "\n")), false)
end
