-- Persistent machine state. UI reads are pure. Only the authority commits changes.
Fieldworks = Fieldworks or {}
local F = Fieldworks
local schema = 1
local castings = {
    PowerTiller={mass=9, life=2, cutter=6, tank=1.50},
    BagMower={mass=8, life=1.5, cutter=4, tank=1.00},
    WheelHoe={mass=3.5, life=1.0}, BedRoller={mass=5, life=.75},
    RowDibbler={mass=3, life=.8}, SprayLine={mass=4, life=.5},
    ChemicalInjector={mass=6,life=.7},
}

local function bounded(n, fallback, high)
    if type(n) ~= "number" or n ~= n or n-n~=0 then return fallback end
    return math.max(0,math.min(n,high))
end

function F.bagLimit(canvas)
    local base = F.option and F.option("BagSize") or 16
    return math.floor(math.max(4,bounded(base,16,60))) * (canvas and 2 or 1)
end

-- v0.1 through v0.3 only stored FWClippings. Retain an overfull legacy bag
-- after a host lowers the capacity, so the owner can still empty every tuft.
function F.gear(tool)
    local kind = F.kind(tool)
    local spec = castings[kind]
    if not spec then return nil end
    local md = tool:getModData()
    local mower = kind == "BagMower"
    local canvas = mower and md.FWCanvas == true
    local n = md.FWClippings
    local clips = mower and type(n) == "number" and n >= 0 and n <= 120 and math.floor(n) or 0
    local life = bounded(md.FWLife,1000,1000)
    local tank = spec.tank or 0
    return {
        kind=kind, tank=tank, fuel=bounded(md.FWFuel,0,tank),
        life=life, edge=spec.cutter and bounded(md.FWEdge,1000,1000) or 1000,
        canvas=canvas, capacity=mower and F.bagLimit(canvas) or 0, clippings=clips,
        revision=math.floor(bounded(md.FWGearRevision,0,2147483646)),
        future=type(md.FWGearVersion)=="number" and md.FWGearVersion>schema,
        finish=life<=300 and "Rusty" or (life<=700 and "Scuffed" or "Clean"),
    }
end

function F.gearReady(tool)
    local g=F.gear(tool)
    if not g or g.future or g.life<=0 then return false,"Broken" end
    if g.edge<=0 then return false,"Dull" end
    return true
end

function F.gearRange(tool)
    local g=F.gear(tool)
    if not g or g.tank<=0 then return 0 end
    local cost=F.cost(g.kind)
    if not cost or cost<=0 then return 0 end
    return math.floor((g.fuel+.000001)/cost)
end

function F.gearWear(tool,sq)
    local spec=castings[F.kind(tool)]
    if not spec then return 0,0 end
    local factor=bounded(F.option and F.option("WearMultiplier") or 1,1,5)
    -- Non-grass ground is more abrasive for ground-engaging tools.
    if sq and (spec.cutter or F.kind(tool)=="WheelHoe" or F.kind(tool)=="BedRoller") then
        local floor=sq:getFloor()
        if floor and type(floor)~="boolean" and floor.getProperties and IsoPropertyType then
            local props=floor:getProperties()
            if props and not props:has(IsoPropertyType.GRASS_FLOOR) then factor=factor*1.5 end
        end
    end
    return factor*spec.life,factor*(spec.cutter or 0)
end

function F.gearWeight(g)
    local extra = g.canvas and .30 or 0
    -- Mower base mass includes the 0.25 light sack. The canvas bag weighs
    -- 0.55, native GrassTuft weighs 0.10 and one litre adds one weight unit.
    return castings[g.kind].mass + extra + g.fuel + g.clippings*.1
end

if isClient() then return end

local function store(player,tool,g,edit)
    if not g or g.future then return false end
    local md=tool:getModData()
    local rev = edit and ((g.revision+1)%2147483647) or g.revision
    -- B42 reads an item's own held model from this key. Clean uses the script's.
    local pushed = F.push and F.push[g.kind]
    local held = md.staticModel
    if pushed then held = g.life<=300 and pushed.model.."_Rusty" or (g.life<=700 and pushed.model.."_Scuffed" or nil) end
    local changed = md.FWGearVersion~=schema or md.FWGearRevision~=rev or md.FWLife~=g.life
        or md.FWFuel~=g.fuel or md.FWEdge~=g.edge or md.FWCanvas~=g.canvas or md.FWClippings~=g.clippings
        or md.staticModel~=held
    if not changed then return true end
    md.staticModel = held
    md.FWGearVersion,md.FWGearRevision,md.FWLife = schema,rev,g.life
    md.FWFuel,md.FWEdge,md.FWCanvas,md.FWClippings=g.fuel,g.edge,g.canvas,g.clippings
    local mass=F.gearWeight(g)
    if g.tank>0 and tool.setActualWeight and tool.setCustomWeight and
            (not tool.getActualWeight or math.abs(tool:getActualWeight()-mass)>.00001) then
        tool:setActualWeight(mass)
        tool:setCustomWeight(true)
        syncItemFields(player,tool)
    end
    syncItemModData(player,tool)
    return true
end

function F.migrateGear(player,tool)
    return store(player,tool,F.gear(tool),false)
end

function F.setBag(player,tool,count)
    local g=F.gear(tool)
    if not g or g.kind~="BagMower" or g.future or type(count)~="number" or count<0
            or count>math.max(g.clippings,g.capacity) or count~=math.floor(count) then return false end
    if g.clippings==count then return true end
    g.clippings=count
    return store(player,tool,g,true)
end

-- Call exactly once per successful plot, after the native world mutation.
function F.useGear(player,tool,sq,fromTank)
    local g=F.gear(tool)
    if not g or not F.gearReady(tool) then return false end
    if fromTank then
        local need=F.cost(g.kind)
        if g.tank<=0 or not need or g.fuel+.000001<need then return false end
        g.fuel=math.max(0,g.fuel-need)
        if g.fuel<.000001 then g.fuel=0 end
    end
    if g.kind=="BagMower" then
        if g.clippings+2>g.capacity then return false end
        g.clippings=g.clippings+2
    end
    local life,edge=F.gearWear(tool,sq)
    g.life,g.edge=math.max(0,g.life-life),math.max(0,g.edge-edge)
    return store(player,tool,g,true)
end

-- Server-only helper for the separately validated maintenance action.
function F.saveService(player,tool,g)
    if F.kind(tool)~=g.kind then return false end
    return store(player,tool,g,true)
end
