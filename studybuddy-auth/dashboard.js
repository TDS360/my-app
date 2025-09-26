 /*
 // Minimal utilities
function el(sel){ return document.querySelector(sel); }
function elAll(sel){ return Array.from(document.querySelectorAll(sel)); }
function announce(msg){ let a=document.getElementById('ariaAnnounce'); if(!a){ a=document.createElement('div'); a.id='ariaAnnounce'; a.setAttribute('aria-live','polite'); a.style.position='absolute'; a.style.left='-9999px'; document.body.appendChild(a);} a.textContent=msg; }

// Slide-over open
document.addEventListener('click', function(e){
  let task = e.target.closest('.task-card');
  if(task && !e.target.closest('.complete-toggle') && !e.target.closest('.start-timer')){
    const id = task.dataset.id;
    openSlideOver(id);
  }
});
function openSlideOver(id){
  const s = document.getElementById('slideOver');
  s.classList.add('open');
  s.setAttribute('aria-hidden','false');
  s.innerHTML = '<h3>Loading…</h3>';
  fetch(`/api/tasks/${id}`).then(r=>r.json()).then(data=>{
    s.innerHTML = `<h3>${data.title}</h3><p>${data.notes||''}</p><button id="closeSO">Close</button>`;
    document.getElementById('closeSO').addEventListener('click', closeSlideOver);
  }).catch(()=>{ s.innerHTML = '<p>Error loading task</p><button id="closeSO">Close</button>'; document.getElementById('closeSO').addEventListener('click', closeSlideOver); });
}
function closeSlideOver(){ let s=document.getElementById('slideOver'); s.classList.remove('open'); s.setAttribute('aria-hidden','true'); }

// Inline complete toggle with undo
document.addEventListener('click', function(ev){
  const btn = ev.target.closest('.complete-toggle');
  if(!btn) return;
  ev.stopPropagation();
  const article = btn.closest('.task-card');
  const id = article.dataset.id;
  const was = btn.getAttribute('aria-pressed') === 'true';
  // optimistic update
  btn.setAttribute('aria-pressed', (!was).toString());
  article.classList.toggle('completed', !was);
  announce(!was ? 'Task marked complete' : 'Task reopened');

  fetch(`/api/tasks/${id}`, {method:'PATCH', headers:{'Content-Type':'application/json'}, body: JSON.stringify({completed: !was})})
    .then(r=> {
      if(!r.ok) throw new Error('Network');
      showUndoToast(id);
    }).catch(()=> {
      btn.setAttribute('aria-pressed', was.toString());
      article.classList.toggle('completed', was);
      announce('Error updating task');
    });
});

function showUndoToast(taskId){
  const t = document.createElement('div'); t.className = 'toast'; t.textContent = 'Marked complete. ';
  const undo = document.createElement('button'); undo.textContent = 'Undo';
  undo.addEventListener('click', async ()=> {
    await fetch('/api/undo_complete', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({id:taskId})});
    t.remove();
    location.reload();
  });
  t.appendChild(undo);
  document.body.appendChild(t);
  setTimeout(()=> t.remove(), 8000);
}

// Drag and drop reordering skeleton
let dragSrc = null;
document.addEventListener('dragstart', e => {
  const t = e.target.closest('.task-card');
  if(!t) return;
  dragSrc = t;
  e.dataTransfer.effectAllowed = 'move';
});
document.addEventListener('dragover', e => {
  e.preventDefault();
  const over = e.target.closest('.task-card');
  if(over && dragSrc && over !== dragSrc) {
    const list = over.parentElement;
    list.insertBefore(dragSrc, over.nextSibling);
  }
});
document.addEventListener('drop', async e => {
  e.preventDefault();
  const ids = elAll('#tasksList .task-card').map(n=>n.dataset.id);
  await fetch('/api/tasks/reorder', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({order:ids})});
});

// Focus quick-add
document.querySelectorAll('.focus-card .presets button').forEach(b=>{
  b.addEventListener('click', ()=> {
    const minutes = b.dataset.min;
    fetch('/api/tasks', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({title:`Focus block ${minutes}m`, duration_min:minutes})})
      .then(()=> location.reload());
  });
});
*/