(()=>{'use strict';if(window.CJLoading)return;const states=new Map();
function begin(target,message='Carregando as informações…',retry=null){if(typeof target==='string')target=document.getElementById(target);if(target&&states.has(target))states.get(target).end();const task=window.CJActivity?.begin(message)||{end(){},error(error){console.error(error)}};let done=false;const out={end(){if(done)return;done=true;if(target){states.delete(target);target.removeAttribute('aria-busy')}task.end()},error(error){out.end();window.CJActivity?.notify('Não foi possível carregar',error?.message||String(error),'error')}};if(target){states.set(target,out);target.setAttribute('aria-busy','true')}return out}
function paint(target,fn,message='Atualizando as informações…'){const task=begin(target,message);requestAnimationFrame(()=>requestAnimationFrame(()=>{try{fn();task.end()}catch(e){task.error(e)}}))}
window.CJLoading={begin,paint,busy:target=>states.has(target)};
})();
