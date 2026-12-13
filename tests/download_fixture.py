"""Controlled native port for offline UI tests. Real helper covered by tests/direct.py."""
from brave import *

def attach(ed,mp4):
    payload=[base64.b64encode(mp4[i:i+65536]).decode('ascii') for i in range(0,len(mp4),65536)]
    ed.eval('''window.nativeRequests=[];window.realConnect=chrome.runtime.connectNative.bind(chrome.runtime);
    window.nativeParts='''+json.dumps(payload)+''';window.fileSize='''+str(len(mp4))+''';
    chrome.runtime.connectNative=name=>{
      if(name!=='local.prismrush.encoder')throw Error('wrong native host');
      let receive,n=0,stopped=false;
      return {onMessage:{addListener:cb=>receive=cb},onDisconnect:{addListener:()=>{}},disconnect:()=>{stopped=true},postMessage:msg=>queueMicrotask(()=>{
        if(stopped)return;
        if(msg.type==='download') {
          nativeRequests.push(msg);receive({type:'fetching'});
          receive({type:'file',format:'play',id:msg.id,bytes:fileSize});
        }else if(msg.type==='next'){
          receive({type:'data',offset:n*65536,data:nativeParts[n++]});
          if(n===nativeParts.length)receive({type:'complete'});
        }
      })};
    };void 0''')
