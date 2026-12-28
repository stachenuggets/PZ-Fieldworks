Fieldworks = Fieldworks or {}
local F = Fieldworks

-- Build 42 resolves IG_UI in the active language, falling back to EN.
function F.text(key, a, b, c)
    local id = "IGUI_Fieldworks_" .. key
    if not getText then return id end
    if c ~= nil then return getText(id, tostring(a), tostring(b), tostring(c)) end
    if b ~= nil then return getText(id, tostring(a), tostring(b)) end
    if a ~= nil then return getText(id, tostring(a)) end
    return getText(id)
end

function F.rowReason(reason)
    local id = "Reason_" .. (reason or "Unavailable")
    local text = F.text(id)
    if text == "IGUI_Fieldworks_" .. id then return F.text("Reason_Unavailable") end
    return text
end
