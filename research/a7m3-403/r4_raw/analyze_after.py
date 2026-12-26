from pathlib import Path
import csv,json,subprocess,sys,statistics as s,collections
root=Path(sys.argv[1]);out=Path(__file__).resolve().parent
binpath=Path(sys.argv[2]).resolve()
rows=json.loads((out/'inventory.json').read_text())
rh='group file exposure roi phase n min max mean std unique gap_gcd mod0 mod1 mod2 mod3 greater_than_neighbor_max equal_to_neighbor_max greater_by4 p99 p999'.split()
ph='group pair exposure roi phase n temporal_noise horizontal_corr vertical_corr'.split()
raw=[];pair=[]
for group in ('14bit after 30s','14bit after bulb'):
    items=[x for x in rows if x['group']==group]
    for exposure in sorted(set(x['exposure'] for x in items)):
        subset=[x for x in items if x['exposure']==exposure]
        for j in range(0,len(subset),2):
            a=subset[j];b=subset[j+1] if j+1<len(subset) else a
            assert all(a[k]==b[k] for k in ('width','height','iso','exposure','cfa','white','black','bits_tag'))
            args=[str(binpath),str(root/group/a['file']),str(root/group/b['file']),str(a['width']),str(a['height']),str(a['offset']),str(b['offset'])]
            for line in subprocess.check_output(args,text=True).splitlines():
                kind,fr,roi,phase,*v=line.split(',')
                if kind=='raw':
                    if a==b and fr=='1':continue
                    raw.append([group,(a,b)[int(fr)]['file'],exposure,roi,phase,*v])
                elif a!=b:pair.append([group,f"{a['file']}+{b['file']}",exposure,roi,phase,*v])
    print('processed',group,flush=True)
for name,fields,data in [('raw_stats.csv',rh,raw),('pair_stats.csv',ph,pair)]:
    with (out/name).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(data)
summary={}
for group in sorted({x[0] for x in raw}):
    for exposure in [None]+sorted({x[2] for x in raw if x[0]==group}):
        rr=[dict(zip(rh,x)) for x in raw if x[0]==group and (exposure is None or x[2]==exposure)]
        pp=[dict(zip(ph,x)) for x in pair if x[0]==group and (exposure is None or x[2]==exposure)]
        meta=[x for x in rows if x['group']==group and (exposure is None or x['exposure']==exposure)]
        sm=lambda rec,k:s.mean(float(x[k]) for x in rec)
        label=group if exposure is None else f'{group} {exposure:g}s'
        summary[label]={'frames':len(meta),'tag_bits':sorted({x['bits_tag'] for x in meta}),'white':sorted({x['white'] for x in meta}),'exposures':dict(collections.Counter(x['exposure'] for x in meta)),
          'n_pixels':sum(int(x['n']) for x in rr),'mod4':[sm(rr,'mod'+str(i)) for i in range(4)],'gap_gcd_values':sorted(set(int(x['gap_gcd']) for x in rr)),
          'mean':sm(rr,'mean'),'unique':sm(rr,'unique'),'neighbor_max_exceed':sm(rr,'greater_than_neighbor_max'),'neighbor_max_equal':sm(rr,'equal_to_neighbor_max'),'neighbor_max_exceed4':sm(rr,'greater_by4'),
          'pair_count':len({x['pair'] for x in pp}),'temporal_noise':sm(pp,'temporal_noise') if pp else None,'horizontal_corr':sm(pp,'horizontal_corr') if pp else None,'vertical_corr':sm(pp,'vertical_corr') if pp else None,
          'per_frame':[{'mod4':[sm(v,'mod'+str(i)) for i in range(4)],'gcd':sorted(set(int(x['gap_gcd']) for x in v))} for f in sorted({x['file'] for x in rr}) for v in [[x for x in rr if x['file']==f]]]}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({k:{a:b for a,b in v.items() if a!='per_frame'} for k,v in summary.items()},indent=2))
