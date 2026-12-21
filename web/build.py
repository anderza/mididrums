from pathlib import Path
import sys
base=Path(__file__).resolve().parent
src=(base/'template.html').read_text(encoding='utf-8')
for key in ['KITDATA','INSTDATA']:
    src=src.replace('/*__'+key+'__*/',(base/(key.lower()+'.json')).read_text(encoding='utf-8'),1)
head,body=src.split('<div class="app">',1)
full='<!doctype html>\n<html lang="ru">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'+head.replace('<meta name="claude:viewport-fit-sides" content="cover">\n','')+'</head>\n<body>\n<div class="app">'+body+'\n</body>\n</html>\n'
out=Path(sys.argv[1]) if len(sys.argv)>1 else base.parent/'app/src/main/assets/index.html'
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(full,encoding='utf-8')
print(out)
