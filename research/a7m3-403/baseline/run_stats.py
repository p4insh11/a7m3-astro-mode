from pathlib import Path
import csv,json,subprocess,sys,statistics as s
root=Path(sys.argv[1]); out=Path(__file__).resolve().parent
rows=json.loads((out/'inventory.json').read_text())
raw=[];pair=[]
for group in sorted({x['group'] for x in rows}):
    items=[x for x in rows if x['group']==group]
    for j in range(0,len(items),2):
        a,b=items[j:j+2]
        assert all(a[k]==b[k] for k in ('width','height','iso','exposure','cfa'))
        args=[str(out/'raw_pair_stats'),str(root/group/a['file']),str(root/group/b['file']),str(a['width']),str(a['height']),str(a['offset']),str(b['offset'])]
        for line in subprocess.check_output(args,text=True).splitlines():
            kind,fr,roi,phase,*v=line.split(',')
            if kind=='raw':
                raw.append([group,items[j+int(fr)]['file'],roi,phase,*v])
            else:pair.append([group,f'{j//2+1}',roi,phase,*v])
    print('processed',group,flush=True)
rh='group file roi phase n min max mean std unique gap_gcd mod0 mod1 mod2 mod3 greater_than_neighbor_max equal_to_neighbor_max greater_by4 p99 p999'.split()
ph='group pair roi phase n temporal_noise horizontal_corr vertical_corr'.split()
for name,fields,data in [('raw_stats.csv',rh,raw),('pair_stats.csv',ph,pair)]:
    with (out/name).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(data)
summary={}
for group in sorted({x['group'] for x in rows}):
    rr=[dict(zip(rh,x)) for x in raw if x[0]==group]
    pp=[dict(zip(ph,x)) for x in pair if x[0]==group]
    sm=lambda rec,k: s.mean(float(x[k]) for x in rec)
    summary[group]={'frames':len([x for x in rows if x['group']==group]),'tag_bits':next(x['bits_tag'] for x in rows if x['group']==group),'exposure':next(x['exposure'] for x in rows if x['group']==group),'mod4':[sm(rr,'mod'+str(i)) for i in range(4)],'gap_gcd_values':sorted(set(int(x['gap_gcd']) for x in rr)),'mean':sm(rr,'mean'),'unique':sm(rr,'unique'),'neighbor_max_exceed':sm(rr,'greater_than_neighbor_max'),'neighbor_max_equal':sm(rr,'equal_to_neighbor_max'),'neighbor_max_exceed4':sm(rr,'greater_by4'),'temporal_noise':sm(pp,'temporal_noise'),'horizontal_corr':sm(pp,'horizontal_corr'),'vertical_corr':sm(pp,'vertical_corr'),'phases':{}}
    for phase in range(4):
        x=[x for x in rr if x['phase']==str(phase)];y=[x for x in pp if x['phase']==str(phase)]
        summary[group]['phases'][str(phase)]={'mean':sm(x,'mean'),'mod0':sm(x,'mod0'),'neighbor_max_exceed':sm(x,'greater_than_neighbor_max'),'neighbor_max_equal':sm(x,'equal_to_neighbor_max'),'neighbor_max_exceed4':sm(x,'greater_by4'),'temporal_noise':sm(y,'temporal_noise'),'horizontal_corr':sm(y,'horizontal_corr'),'vertical_corr':sm(y,'vertical_corr')}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps({g:{k:v for k,v in a.items() if k!='phases'} for g,a in summary.items()},indent=2))
