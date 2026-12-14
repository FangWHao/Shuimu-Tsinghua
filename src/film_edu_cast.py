"""Extra walking beats on the two flat public forecourts in the J reel.

Keep each linked shape-key walk, clothing, accessories, stride length and pace.
Only translate and rotate the walk in the plane of the paving.
"""
from math import atan2, hypot, sin, cos, radians
import bpy
from motion import plot

def add(sc,cam,spec):
    k=spec['key']
    people=bpy.data.collections.new('34 课间 • '+k)
    sc.collection.children.link(people)
    roots={child.name.split(' | ')[-1]:child.parent for child in sc.objects
           if child.parent is not None and 'm/s' in child.parent and ' | ' in child.name}
    def walk(asset,x,y,height,dx,dy):
        source=roots[asset]
        actor=source.copy()
        actor.animation_data_clear()
        actor.name='课间 • '+asset
        people.objects.link(actor)
        for ob in source.children:
            child=ob.copy()
            child.parent=actor
            people.objects.link(child)
        v=source['m/s']/hypot(dx,dy)/24
        f=spec['start']
        offsets=(-4,spec['count']+3)
        pose={('location',0):[x+i*dx*v for i in offsets],
              ('location',1):[y+i*dy*v for i in offsets],
              ('location',2):[height]*2,('rotation_euler',2):[atan2(-dx,dy)]*2}
        plot(actor,[f+i for i in offsets],pose)
    if k=='J03':
        a=radians(48.187)
        c,s=cos(a),sin(a)
        for asset,u,w,d in (('campus_walkcoat_steps11',-29.95,.63,1),
                             ('campus_walkcoat_steps07',-10.16,-.79,-1)):
            walk(asset,144+c*u-s*w,61+s*u+c*w,.079,d*c,d*s)
    if k=='J05':
        walk('campus_walkcoat_steps11',39.85,-83.7,3.17,1,.19)
        walk('steps08',39.63,-82.59,3.17,1,.21)
        walk('campus_boots_steps03',58.13,-101.9,3.161,-.18,1)
        walk('steps10',64.09,-73.25,3.171,-.91,.22)
        walk('steps06',63.78,-74.46,3.171,-.93,.22)
    sc.frame_set(spec['start'])
