"""Repeat DRC with 0.20 mm hole & edge constraints on a copy only.
Separate checks for pad-to-track and pad-to-pad clearances. This is a screen, not a CAM review.
"""
import json
from pathlib import Path
import subprocess
import shutil
from tempfile import TemporaryDirectory

root=Path('out/revb/dfm')
root.mkdir(parents=True,exist_ok=True)
other=0
for name in ('core','dock-base','dock-contact'):
    with TemporaryDirectory() as tmp:
        b=Path(tmp)/name/('maratus-'+name+'.kicad_pcb')
        shutil.copytree('hardware/'+name,b.parent,dirs_exist_ok=True)
        (Path(tmp)/'lib').symlink_to(Path('hardware/lib').resolve(),target_is_directory=True)
        pro=b.with_suffix('.kicad_pro')
        dru=b.with_suffix('.kicad_dru')
        p=json.loads(pro.read_text())
        r=p['board']['design_settings']['rules']
        # JLCPCB 1 oz minimums, no imported project clearance, custom rule or exclusion.
        lim = .10 if name=='dock-contact' else .09
        r['min_clearance']=lim
        r['min_track_width']=lim
        r.update(min_hole_clearance=.20,min_hole_to_hole=.20,min_via_diameter=.35,min_via_annular_width=.075)
        for cl in p['net_settings']['classes']:
            cl['clearance']=lim
        p['board']['design_settings']['drc_exclusions']=[]
        for check in ['copper_edge_clearance','clearance','hole_clearance','track_width']:
            p['board']['design_settings']['rule_severities'][check]='error'
        r['min_copper_edge_clearance']=.20
        pro.write_text(json.dumps(p))
        d='(version 1)'
        d+="""
(rule "PTH probe"
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && B.Type == 'Track'")
  (constraint hole_clearance (min 0.28mm)))
(rule "Pad to track probe"
  (condition "A.Type == 'Pad' && B.Type == 'Track'")
  (constraint clearance (min 0.1mm)))
(rule "SMD to SMD probe"
  (condition "A.Type == 'Pad' && A.Pad_Type == 'SMD' && B.Type == 'Pad' && B.Pad_Type == 'SMD'")
  (constraint clearance (min 0.15mm)))
"""
        dru.write_text(d + """
(rule "Inner plated hole to copper"
  (layer inner)
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'")
  (constraint hole_clearance (min 0.30mm)))
""")
        path=(root/(name+'-dfm.json')).resolve()
        subprocess.run(['kicad-cli','pcb','drc','--format','json','--refill-zones','--all-track-errors','--severity-all','-o',str(path),str(b)],check=True,stdout=subprocess.DEVNULL)
        data=json.loads(path.read_text())
        v=data['violations']
        print(name, '0.20 mm drill-to-copper probe:', len(v), 'findings, unconnected:', len(data['unconnected_items']))
        for problem in v + data['unconnected_items']:
            labels = [i['description'] for i in problem['items']]
            locator = (problem['type'] == 'hole_clearance' and len(labels) == 2
                       and 'actual 0.1944 mm' in problem['description']
                       and any('NPTH pad of J1' in s for s in labels)
                       and any('Pad ' in s and '[GND] of J1' in s for s in labels))
            print('  CAM REVIEW' if locator else '  INVESTIGATE', *labels, problem['description'])
            other += int(not locator)
if other:
    raise SystemExit('Inspect unexpected results under out/revb/dfm')
