require "Fieldworks_Core"
require "Fieldworks_AutoInject"
require "Fieldworks_Gear"
local F=Fieldworks

-- Timed service requests contain an operation and the real inventory item.
-- All costs/returns are resolved again by the authority at completion.
F.services = {
    Fill={time=68}, Drain={time=82},
    FitBlade={time=92, need="Fieldworks.MowerBlade", give="Fieldworks.BluntBlade"},
    FitTines={time=118, need="Fieldworks.TillerTines", give="Fieldworks.WornTines"},
    FitCanvas={time=42, need="Fieldworks.CanvasCatcher", give="Fieldworks.LightCatcher"},
    FitLight={time=42, need="Fieldworks.LightCatcher", give="Fieldworks.CanvasCatcher"},
    Repair={time=108,need="Fieldworks.ServiceKit"},
    Salvage={time=176},
}

-- Each output is strictly less than the source recipe's material count.
-- Deliberately exclude blades, bags, retained tools and installed fuel.
F.salvage = {
    PowerTiller={{"Base.EngineParts",1},{"Base.MetalPipe",1},{"Base.Screws",2}},
    BagMower={{"Base.EngineParts",1},{"Base.Screws",2}},
    WheelHoe={{"Base.Screws",2}},
    BedRoller={{"Base.MetalPipe",1},{"Base.Screws",2}},
    RowDibbler={{"Base.SmallSheetMetal",1},{"Base.Nails",2}},
    ChemicalInjector={{"Base.MetalPipe",1},{"Base.RubberHose",1},{"Base.ScrapMetal",1}},
    SprayLine={{"Base.RubberHose",1},{"Base.ScrapMetal",1}},
}

local function protected(item)
    return item:isEquipped() or item:isFavorite()
end

-- Empty vessels must be gasoline cans. A partly filled petrol container
-- may receive the same fuel. Do not repurpose an empty drinking bottle.
function F.transferAmount(g,op,item)
    if not g or g.tank<=0 then return 0 end
    local fluid=item:getFluidContainer()
    if not fluid or fluid:isMixture() then return 0 end
    local amount=fluid:getAmount()
    local petrol=amount>0 and fluid:contains(Fluid.Petrol)
    if op=="Fill" and petrol then
        return math.min(amount,g.tank-g.fuel)
    end
    if op=="Drain" and (petrol or (fluid:isEmpty() and item:hasTag(ItemTag.PETROL))) then
        return math.min(g.fuel,fluid:getFreeCapacity())
    end
    return 0
end

function F.serviceAllowed(g,tool,op,part)
    local spec=F.services[op]
    if not g or g.future or not spec or not part then return false end
    if spec.need and (part:getFullType()~=spec.need or protected(part)) then return false end
    if op=="Fill" or op=="Drain" then return F.transferAmount(g,op,part)>.000001 end
    if op=="Repair" then return g.life<1000 end
    if op=="FitBlade" then return g.kind=="BagMower" and g.edge<1000 end
    if op=="FitTines" then return g.kind=="PowerTiller" and g.edge<1000 end
    if op=="FitCanvas" or op=="FitLight" then
        local bigger=op=="FitCanvas"
        return g.kind=="BagMower" and g.canvas~=bigger and g.clippings<=F.bagLimit(bigger)
    end
    if op=="Salvage" then
        return g.life<=0 and part==tool and g.fuel<=.000001 and g.clippings==0 and
            not g.canvas and not protected(tool) and not F.auto.loaded(tool)
    end
    return false
end

function F.validateService(player,item,op,part,revision)
    local tool=F.owned(player,item)
    if not tool or not part then return nil end
    local inv=player:getInventory()
    local candidate=inv:getItemById(part:getID())
    if not candidate or candidate:getContainer()~=inv or candidate:getFullType()~=part:getFullType() then return nil end
    local g=F.gear(tool)
    if g.revision==revision and F.serviceAllowed(g,tool,op,candidate) then
        return tool,candidate,g
    end
end

function F.serviceText(key,a,b,c)
    local name="ContextMenu_FWService_"..key
    if c~=nil then return getText(name,tostring(a),tostring(b),tostring(c)) end
    if b~=nil then return getText(name,tostring(a),tostring(b)) end
    if a~=nil then return getText(name,tostring(a)) end
    return getText(name)
end
