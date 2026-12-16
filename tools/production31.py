"""Build the 3.1 release from the preserved 3.0 archive and repository skills."""
import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

skills = Path('.agents/skills')
with ZipFile(sys.argv[1]) as z:
    files = {k: z.read(k) for k in z.namelist()}
for path in ('plugin.json', '.codex-plugin/plugin.json'):
    manifest = json.loads(files[path])
    assert manifest['version'] == '3.0.0'
    manifest['version'] = '3.1.0'
    ui = manifest.get('extensions', {}).get('com.openai', manifest)['interface']
    ui['shortDescription'] = 'Монтаж и инфографика YouTube'
    ui['longDescription'] = manifest['description'] = (
        'Смонтируй ролик, переделай концовку или добавь инфографику. '
        'YouTube Production помогает выбрать этапы работы, подготовить сценарий, '
        'раскадровку, анимацию и звук, проверить готовый файл и передать его автору.')
    files[path] = (json.dumps(manifest, ensure_ascii=False, indent=2)+'\n').encode()
for name in ['production-manager','production-audit','infographic-design']:
    for f in (skills/name).rglob('*'):
        if f.is_file() and f.suffix in ('.md','.py','.yaml'):
            files['skills/'+str(f.relative_to(skills))] = f.read_bytes()
# Retain the cloud-specific paths and local references of the installed package.
for name in ['video-editor','motion-director','motion-qa','video-export','motion-style']:
    source = (skills/name/'SKILL.md').read_text()
    title, change = source.split('\n# ',1)[1].split('\n\n')[:2]
    for path in list(files):
        primary = path == f'skills/{name}/SKILL.md'
        if not primary and not path.endswith(f'/references/{name}.md'):
            continue
        content = files[path].decode()
        if primary:
            content = content.replace(content.splitlines()[2], source.splitlines()[2], 1)
        anchor = '# '+title+'\n\n'
        assert content.count(anchor) == 1, path
        files[path] = content.replace(anchor,anchor+change+'\n\n',1).encode()
names = {p.split('/')[1] for p in files if p.endswith('/SKILL.md')}
assert names == {p.parent.name for p in skills.glob('*/SKILL.md')} and len(names)==16
for name in names:
    assert files[f'skills/{name}/SKILL.md'].decode().startswith('---\nname: '+name+'\ndescription: ')
with ZipFile(sys.argv[2], 'w', ZIP_DEFLATED) as z:
    for path, data in sorted(files.items()):
        z.writestr(path, data)
with ZipFile(sys.argv[2]) as z:
    assert not z.testzip()
print(len(files), 'files,',len(names),'skills')
