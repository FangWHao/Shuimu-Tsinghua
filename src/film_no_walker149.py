"""Omit the below-terrace walk in Shui Mu Qing Hua. Never alter shared people assets."""
def add(sc,cam,spec):
    if spec['key']!='K07':return
    roots=[o for o in sc.objects if o.parent is None and o.name.endswith(' • 课间 • 7')
           and abs(o.get('m/s',0)-.8539752029564437)<1e-5
           and any(c.name.endswith(' | campus_marine_steps20') for c in o.children_recursive)]
    assert len(roots)==1,[o.name for o in roots]
    actor=roots[0]
    for ob in (actor,*actor.children_recursive):
        ob.hide_render=True
        ob.hide_viewport=True
    sc['no_walker149']=actor.name
    print('K07 omit',actor.name,len(actor.children_recursive),flush=True)
