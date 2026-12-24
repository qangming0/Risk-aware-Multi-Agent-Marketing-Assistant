"""Content-addressed review submission package; no envs,private mappings or recursive ZIP."""
from pathlib import Path
import subprocess,json,hashlib,zipfile,re
R=Path(__file__).resolve().parents[1];OUT=R/'output/submission';OUT.mkdir(parents=True,exist_ok=True)
names=set(subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=R).decode().split('\0'));names.discard('')
base=json.loads((R/'docs/development/v0.5.0-baseline-integrity.json').read_text());protected=set(base['protected_hashes'])|set(base['original_tests'])
chosen=[];excluded=[]
for n in sorted(names|protected):
 p=R/n
 allowed=n.startswith(('marketing_team/','ui/','evaluation/','tests/','scripts/','docs/report/','docs/final-integration/','output/pdf/','output/evaluation/','.streamlit/','static/','docs/ui/')) or n in ('README.md','cli.py','app.py','app_supervisor.py','.gitattributes','.gitignore','.env.example','docs/development/v0.5.0-baseline-integrity.json','slides-beamer/main.pdf') or p.name.startswith('requirements') or n in protected
 private=any(x in n.lower() for x in ('private-mapping','private_reblind','reviewer-a','reviewer-b','backup-quiz')) or (p.name.startswith('.env') and p.name!='.env.example') or '__pycache__' in n or p.suffix in ('.pyc','.sqlite3','.log')
 if n.startswith('evaluation/results/') and n not in protected:allowed=False
 if allowed and not private and p.is_file() and not n.startswith('output/submission/'):chosen.append(n)
 elif allowed:excluded.append(n)
assert all(n in chosen for n in protected),'Protected package dependency excluded'
pat=re.compile(rb'(?:gsk_[A-Za-z0-9]{24,}|AIza[A-Za-z0-9_-]{30,}|gh[pousr]_[A-Za-z0-9]{25,}|sk-proj-[A-Za-z0-9_-]{30,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)')
rows=[]
for n in chosen:
 raw=(R/n).read_bytes();matches=list(pat.finditer(raw))
 # Explicit synthetic key fixture retained for redaction regressions,never a real credential.
 if matches and not (n.startswith('tests/') and all(b'fake' in m[0].lower() for m in matches)):raise ValueError('Potential secret signature in '+n+';value withheld')
 purpose='application source' if n.startswith(('marketing_team/','ui/')) or n in ('app.py','app_supervisor.py','cli.py') else 'evaluation/test reproducibility' if n.startswith(('evaluation/','tests/')) else 'documentation and shareable deliverable' if n.startswith(('docs/','output/')) else 'build tooling/dependencies'
 rows.append({'path':n,'purpose':purpose,'size_bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
closure=json.loads((R/'docs/final-integration/evidence-final/current-source-verification.json').read_text())
assert closure.get('validation_status')=='PASS','Canonical engineering gate has not passed'
manifest={'format':'CS311-review-submission-v3','source_base_commit':closure['starting_checkpoint'],'runtime_verification_source':closure['tested_source'],'identity':'Per-file hashes and tested staged tree;publication commit recorded externally to avoid circularity','status':'ENGINEERING_VERIFIED_HUMAN_ACCEPTANCE_PENDING','limitations':['Literal budget guard supports bounded explicit syntax,not general financial parsing','C original raw archives unavailable','Human re-evaluation required','Defense slides are slides-beamer/main.pdf;the old 16-slide PPTX deck was removed on 2026-12-24','Unknown university submission rules not certified'],'excluded_sensitive_or_unneeded':excluded,'files':rows}
data=(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n').encode();(OUT/'MANIFEST.json').write_bytes(data)
zip_path=OUT/'CS311_Final_Submission.zip'
with zipfile.ZipFile(zip_path,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for row in rows:
  info=zipfile.ZipInfo('CS311/'+row['path'],date_time=(2026,12,16,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o644<<16;z.writestr(info,(R/row['path']).read_bytes())
 info=zipfile.ZipInfo('CS311/MANIFEST.json',date_time=(2026,12,16,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
with zipfile.ZipFile(zip_path) as z:
 assert z.testzip() is None
 assert len(z.namelist())==len(rows)+1
 for row in rows:assert hashlib.sha256(z.read('CS311/'+row['path'])).hexdigest()==row['sha256']
 assert not any(x.startswith('/') or '..' in Path(x).parts or x.endswith('.zip') for x in z.namelist())
# Only packaging and report-building tooling (not imported by the app or tests) may differ from the gated blobs; the delta is recorded.
# The three deck/figure builders were deleted together with the old PPTX deck; their current_blob is null.
TOOLING_DELTA_ALLOWED={'scripts/package_final_submission.py','scripts/build_task_c_report.py','scripts/build_final_figures.py','scripts/build_final_presentation.py','scripts/render_final_presentation_preview.py'}
blob=lambda name:subprocess.check_output(['git','hash-object',str(R/name)],text=True).strip() if (R/name).is_file() else None
delta={name:{'tested_blob':digest,'current_blob':blob(name)} for name,digest in closure['tested_source']['source_objects'].items()}
delta={name:row for name,row in delta.items() if row['tested_blob']!=row['current_blob']}
assert set(delta)<=TOOLING_DELTA_ALLOWED,'Runtime/test delta after canonical gate: '+','.join(sorted(set(delta)-TOOLING_DELTA_ALLOWED))
matches=True
result={'archive':str(zip_path.relative_to(R)),'sha256':hashlib.sha256(zip_path.read_bytes()).hexdigest(),'size_bytes':zip_path.stat().st_size,'file_count':len(rows),'internal_manifest':'CS311/MANIFEST.json','all_file_hashes_verified':True,'excluded_private':excluded,'runtime_matches_tested_snapshot':matches,'runtime_changed_from_previous_release':True,'tested_source':closure['tested_source']['staged_tree'],'post_gate_tooling_delta':{'scope':'Packaging,report and old-deck tooling only (not imported by the app or tests);current_blob null means the file was deleted; every other gated source object is unchanged.','paths':delta}}
(OUT/'ARCHIVE_VERIFICATION.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
