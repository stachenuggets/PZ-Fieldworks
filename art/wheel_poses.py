"""Export support-wheel poses for B42's two-slot hand model interface.
The native animation timeline selects one of the sampled chassis models.
The secondary slot is always free for the independently revolving cutter.
"""
import uuid
from pathlib import Path
from xml.etree import ElementTree as ET
from mathutils import Matrix,Vector
from mechanics import SUPPORTS
import push

MEDIA=Path(__file__).resolve().parents[1]/'Fieldworks/42/media'
INTERVALS=16

def generate(kind,grips,mesh,groups,held,write_part):
    c=push.DRIVES[kind]
    travel=[push.generate(kind,j/c.steps).points['Prop1'][1]*push.METRES for j in range(c.steps+1)]
    travel=[v-travel[0] for v in travel]
    # A few millimetres of tiller vibration at the rear stop stay at pose zero.
    assert min(travel)>-.0041
    maximum=max(travel)
    axes=[]
    for tag,(distance,radius) in SUPPORTS[kind].items():
        vs={v for f in groups[tag] for v in mesh.polygons[f].vertices}
        center=Vector((0,grips[1]-distance,radius))*80
        axes.append((radius,center,[(v,mesh.vertices[v].co.copy()) for v in vs]))
    for i in range(1,INTERVALS+1):
        for radius,center,vertices in axes:
            rotation=Matrix.Rotation(maximum*i/INTERVALS/radius,3,'X')
            for index,orig in vertices:
                mesh.vertices[index].co=center+rotation@(orig-center)
        mesh.update()
        write_part(kind,grips,mesh,held,False,f'FW_Roll_{kind}_{i}')
    for _,_,vertices in axes:
        for v,orig in vertices: mesh.vertices[v].co=orig
    mesh.update()
    file=MEDIA/'AnimSets/player/actions'/f'FW_Push{kind}.xml'
    tree=ET.parse(file)
    root=tree.getroot()
    for node in root.findall("m_Events"):
        if node.findtext("m_EventName")=="FW_Wheel":root.remove(node)
    last=0
    for f,d in enumerate(travel[1:],1):
        pose=max(0,round(INTERVALS*d/maximum))
        # Fire at every half-step crossing in the interpolated handle motion.
        # A fast part of the stroke can pass two boundaries in one source frame.
        while pose!=last:
            step=1 if pose>last else -1
            boundary=(last+.5*step)*maximum/INTERVALS
            u=(boundary-travel[f-1])/(d-travel[f-1])
            assert 0<=u<=1
            last+=step
            key=f'Fieldworks:{kind}:{f}:{last}'
            node=ET.SubElement(root,'m_Events',x_name=str(uuid.uuid5(uuid.NAMESPACE_OID,key)))
            ET.SubElement(node,'m_EventName').text='FW_Wheel'
            ET.SubElement(node,'m_TimePc').text=f'{(f-1+u)/c.steps:.8f}'
            ET.SubElement(node,'m_ParameterValue').text=str(last)
    assert last==0
    ET.indent(tree,space='    ')
    tree.write(file,encoding="utf-8",xml_declaration=True)
