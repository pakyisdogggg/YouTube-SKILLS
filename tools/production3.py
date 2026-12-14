"""Assemble this release over the verified portable 2.0.0 archive. Run at repo root."""
import json
from pathlib import Path
from sys import argv
from zipfile import ZipFile, ZIP_DEFLATED

base=Path('.agents/skills')
with ZipFile(argv[1]) as z:
    files={k:z.read(k) for k in z.namelist()}
for n in ('plugin.json','.codex-plugin/plugin.json'):
    m=json.loads(files[n])
    assert m['version']=='2.0.0'
    m['version']='3.0.0'
    i=m.get('extensions',{}).get('com.openai',m)['interface']
    i['longDescription']=m['description']='Подготовка видео для YouTube от сценария до экспорта. Монтаж, раскадровка и анимация в HyperFrames, семь разборов, библиотека эффектов, выбор инструментов, звук и проверка с учётом предпочтений канала.'
    files[n]=(json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode()
for skill in ('motion-art-director','motion-effects','motion-styles','motion-tools','motion-feedback'):
    for p in (base/skill).rglob('*'):
        if p.is_file() and p.suffix in ('.md','.js'):
            files[str(p.relative_to('.agents'))]=p.read_bytes()
for i in range(1,8):
    files[f'skills/motion-reference/references/R{i}.md']=Path(f'ref/R{i}.md').read_bytes()
for skill,anchor in [('motion-director','## До раскадровки'),('motion-qa','## Сравни с референсом'),('video-editor','## Подготовка'),('motion-reference','# Разбор референса')]:
    block=(base/skill/'SKILL.md').read_text().split(anchor+'\n\n')[1].split('\n\n')[0]
    for n in list(files):
        if n==f'skills/{skill}/SKILL.md' or n.endswith(f'/references/{skill}.md'):
            old=files[n].decode()
            assert anchor in old
            addition=block
            if skill=='motion-reference' and '/references/' in n:
                addition=block.replace('этого навыка','навыка motion-reference')
            files[n]=old.replace(anchor,anchor+'\n\n'+addition,1).encode()
names={p.split('/')[1] for p in files if p.endswith('/SKILL.md')}
assert len(names)==13 and names=={p.parent.name for p in base.glob('*/SKILL.md')}
for name in names:
    s=files[f'skills/{name}/SKILL.md'].decode()
    assert s.startswith('---\nname: '+name+'\ndescription: ')
assert 'Дождись явного «ок»' in files['skills/motion-director/SKILL.md'].decode()
with ZipFile(argv[2],'w',ZIP_DEFLATED) as z:
    for k,v in sorted(files.items()):
        z.writestr(k,v)
with ZipFile(argv[2]) as z:
    assert not z.testzip()
print(len(files),'files,',len(names),'skills')
