"""Per-tool axes in metres. Forward distances are measured from the grips."""
from math import tau
# forward axis position, axle height, signed shaft revolutions per loop
# Zero revolutions mean a ground-driven X axle with radius equal to height.
AXLES={
    "PowerTiller": (.942,.168,-2),
    "BagMower": (1.060,.030,-5),  # +Z in Blender after reflecting forward Y
    "BedRoller": (1.119,.172,0),
    "RowDibbler": (1.270,.248,0),
    "WheelHoe": (1.3605,.169,0),
}
# Additional independent rolling axes available to the Blender rig.
SUPPORTS={
    "PowerTiller":{"Transport":(.859-.264,.118)},
    "BagMower":{"Front":(1.036+.233,.099),"Rear":(1.036-.221,.120)}
}
WHEELS={
    "BedRoller":{"Diamond mesh","Rolled drum edge","Internal spider","Spider boss"},
    "RowDibbler":{"Rolled silver band","Turned side flange","Wheel spoke","Dibble socket",
                  "Dibble peg","Blunt tip","Index stud","Cast center"},
    "WheelHoe":{"Ribbed garden tire","Pressed wheel","Traction cleat","Stamped spoke","Wheel center"}
}

def assembly(kind,obj):
    name=obj.name.removeprefix('SM_').split('.')[0]
    if name in WHEELS.get(kind,()) or name.startswith(('Rotor |','Mower rotor |')):
        return 'Drive'
    if name.startswith('Tire |'):
        if kind=='PowerTiller':
            return 'Transport'
        assert kind=='BagMower'
        return 'Front' if sum(v.co.y for v in obj.data.vertices)<0 else 'Rear'
    return 'Frame'


def rotation(kind,stroke,phase):
    """Positive Y is forward before conversion from animation to Blender."""
    _,radius,turns=AXLES[kind]
    return tau*phase*turns if turns else -stroke/radius
