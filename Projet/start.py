import os
import secrets
import sys
import webbrowser
from pathlib import Path

def configure():
    if not Path('.env').exists():
        with open('.env','x',encoding='utf-8') as file:
            for line in Path('.env.example').read_text().splitlines():
                print(line+secrets.token_urlsafe(32) if line.endswith('_KEY=') else line,file=file)
    for line in Path('.env').read_text(encoding='utf-8-sig').splitlines():
        if '=' in line and not line.startswith('#'):
            k,v=line.split('=',1)
            os.environ.setdefault(k,v.strip())
    if os.getenv('OLLAMA_URL')=='http://host.docker.internal:11434':
        os.environ['OLLAMA_URL']='http://127.0.0.1:11434'
    if not os.getenv('MAINTAI_API_KEY') or not os.getenv('MAINTAI_ADMIN_KEY') or os.environ['MAINTAI_API_KEY']==os.environ['MAINTAI_ADMIN_KEY']:
        sys.exit('Configurer deux clés distinctes dans .env')

if __name__=='__main__':
    configure()
    if '--init' in sys.argv:
        sys.exit()
    import uvicorn
    class Server(uvicorn.Server):
        async def startup(self,sockets=None):
            await super().startup(sockets)
            if self.started and '--no-browser' not in sys.argv:
                webbrowser.open('http://127.0.0.1:'+str(port)+'/#'+os.environ['MAINTAI_ADMIN_KEY'])
    port=int(os.getenv('MAINTAI_PORT','8090'))
    Server(uvicorn.Config('maintai.api:app',host='127.0.0.1',port=port,access_log=False)).run()

