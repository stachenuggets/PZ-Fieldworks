Fieldworks = Fieldworks or {}
local bounds = {
    BagSize={16,4,60,true},
    FuelMultiplier={1,0.25,5,false},
    WearMultiplier={1,0,5,false},
    NoiseMultiplier={1,0,5,false},
    LootMultiplier={1,0,10,false},
    MulchHours={72,1,336,true},
    HoseReach={8,1,12,true},
}
function Fieldworks.option(name)
    local spec = bounds[name]
    local options = SandboxVars and SandboxVars.Fieldworks
    local n = type(options)=="table" and options[name]
    if type(n)~="number" or n-n~=0 then return spec[1] end
    n = math.min(spec[3],math.max(spec[2],n))
    return spec[4] and math.floor(n) or n
end
