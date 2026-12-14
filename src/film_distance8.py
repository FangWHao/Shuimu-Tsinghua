"""Restore the coverage-filtered atmospheric AOVs after all per-shot material edits."""
def add(sc,cam,spec):
    import emulsion,bpy
    def missing():
        return [m.name for m in bpy.data.materials if m.users and m.node_tree and
                emulsion.TAG not in m.node_tree.nodes and
                any(n.type=='OUTPUT_MATERIAL' and n.is_active_output and n.inputs['Surface'].is_linked for n in m.node_tree.nodes)]
    before=missing()
    if before:
        emulsion.surfaces(sc)
        assert not missing(), 'Missing distance in '+spec['key']+' after assigning the aerial perspective pass'
    print('DISTANCE8',spec['key'],len(before),before[:5],flush=True)
