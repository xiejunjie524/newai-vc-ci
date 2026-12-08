(() => {
  'use strict';
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const labels = { automotive:'汽车与出行',digital:'数码与消费',research:'大模型与研究',products:'AI 产品',developers:'开发者工具',hardware:'智能硬件',industry:'产业与政策',technology:'科技前沿' };
  const storageKey = 'newai-vc-reading-v1';
  const store = { get(key) { try { return localStorage.getItem(key); } catch { return null; } }, set(key,value) { try { localStorage.setItem(key,value); return true; } catch { return false; } } };
  const validSlug = value => typeof value === 'string' && /^[a-zA-Z0-9_-]+$/.test(value);
  function readSaved() { try { const value = JSON.parse(store.get(storageKey) || '[]'); return Array.isArray(value) ? value.filter(validSlug).slice(0,1000) : []; } catch { return []; } }
  let saved = readSaved();
  let toastTimer;
  function toast(message) { const target=$('#toast'); if(!target) return; clearTimeout(toastTimer); target.textContent=message; target.hidden=false; toastTimer=setTimeout(()=>target.hidden=true,2400); }
  function icon(name) { const svg=document.createElementNS('http://www.w3.org/2000/svg','svg'); svg.setAttribute('class','icon'); svg.setAttribute('aria-hidden','true'); const use=document.createElementNS('http://www.w3.org/2000/svg','use'); use.setAttribute('href',`/assets/icons.svg#${name}`); svg.append(use); return svg; }
  function element(tag,className,text) { const node=document.createElement(tag); if(className) node.className=className; if(text) node.textContent=text; return node; }
  function syncSaved() { $$('[data-save]').forEach(button=> { const active=saved.includes(button.dataset.save); button.setAttribute('aria-pressed',String(active)); button.setAttribute('aria-label',active?'取消收藏资讯':'收藏资讯'); button.title=active?'取消收藏':'稍后读'; }); const badge=$('#saved-badge'); if(badge) { badge.textContent=saved.length>99?'99+':String(saved.length); badge.hidden=!saved.length; } }
  function setTheme(theme) { document.documentElement.dataset.theme=theme; $('#theme')?.setAttribute('aria-label',theme==='dark'?'切换浅色主题':'切换深色主题'); }
  setTheme(store.get('newai-vc-theme')==='dark'?'dark':'light');
  $('#theme')?.addEventListener('click',()=> { const theme=document.documentElement.dataset.theme==='dark'?'light':'dark'; setTheme(theme); store.set('newai-vc-theme',theme); });
  async function copy(text) { try { await navigator.clipboard.writeText(text); toast('已复制'); } catch { toast('复制失败，请稍后重试'); } }
  document.addEventListener('click',event=> {
    const copyButton=event.target.closest('[data-copy]');
    if(copyButton) copy(copyButton.dataset.copy);
    const button=event.target.closest('[data-save]');
    if(!button) return;
    const slug=button.dataset.save;
    const next=saved.includes(slug)?saved.filter(item=>item!==slug):[slug,...saved].slice(0,1000);
    if(!store.set(storageKey,JSON.stringify(next))) return toast('当前浏览器无法保存收藏');
    saved=next; syncSaved(); if(state.saved) render(); toast(saved.includes(slug)?'已加入稍后读':'已移出稍后读');
  });
  window.addEventListener('storage',event=> { if(event.key===storageKey) { saved=readSaved(); syncSaved(); if(state.saved) render(); } });
  $('#share')?.addEventListener('click',async()=> { const data={title:document.title,url:$('link[rel="canonical"]').href}; if(navigator.share) { try { await navigator.share(data); } catch(error) { if(error.name!=='AbortError') copy(data.url); } } else copy(data.url); });
  let catalog;
  let pending;
  let state={category:'all',query:'',language:'all',sort:'newest',saved:false,visible:18};
  const list=$('#feed-list');
  const initial=list?Array.from(list.children):[];
  let featured=[];
  try { featured=JSON.parse(list?.dataset.featured || '[]'); } catch { /* Preserve static rows if metadata is unavailable. */ }
  function readLocation() { const params=new URLSearchParams(location.search); const category=params.get('category'); state={category:labels[category]?category:'all',query:(params.get('q')||'').slice(0,120),language:['en','zh'].includes(params.get('lang'))?params.get('lang'):'all',sort:params.get('sort')==='oldest'?'oldest':'newest',saved:params.get('saved')==='1',visible:18}; }
  function updateURL(push=false) { const params=new URLSearchParams(); if(state.category!=='all') params.set('category',state.category); if(state.query) params.set('q',state.query); if(state.language!=='all') params.set('lang',state.language); if(state.sort!=='newest') params.set('sort',state.sort); if(state.saved) params.set('saved','1'); const url='/'+(params.size?'?'+params:''); if(url!==location.pathname+location.search) history[push?'pushState':'replaceState'](null,'',url); }
  function row(item) {
    const href=`/stories/${item.slug}/`;
    const article=element('article','news-row'); article.dataset.slug=item.slug;
    const body=element('div','row-body'); const meta=element('div','story-meta');
    const category=element('a','category-tag',labels[item.category] || '科技前沿'); category.href=`/?category=${item.category}`;
    meta.append(category,element('span','',item.source));
    const value=item.published_at||item.first_seen; const timestamp=Date.parse(value);
    if(Number.isFinite(timestamp)) { const time=element('time','',new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(timestamp)); time.dateTime=value; meta.append(time); }
    if(item.lang==='en') meta.append(element('span','language','EN'));
    const heading=element('h3'); const title=element('a','',item.title); title.href=href; if(item.lang==='en') title.lang='en'; heading.append(title); body.append(meta,heading);
    if(item.summary) body.append(element('p','row-summary',item.summary));
    const bottom=element('div','row-bottom'); const read=element('a','read-more','查看摘要 '); read.href=href; read.append(icon('arrow-up-right')); const save=element('button','icon-button save'); save.type='button'; save.dataset.save=item.slug; save.append(icon('bookmark')); bottom.append(read,save); body.append(bottom); article.append(body);
    if(/^\/assets\/images\/[a-z0-9-]+\.webp$/i.test(item.image || '')) { const visual=element('a','row-image'); visual.href=href; visual.tabIndex=-1; visual.setAttribute('aria-hidden','true'); const image=element('img'); image.src=item.image; image.alt=''; image.width=960; image.height=600; image.loading='lazy'; image.decoding='async'; const variants=(Array.isArray(item.image_variants)?item.image_variants:[]).filter(item=>/^\/assets\/images\/[a-z0-9-]+\.webp$/i.test(item.src || '') && Number.isInteger(item.width)); if(variants.length) { image.srcset=variants.map(item=>`${item.src} ${item.width}w`).join(', '); image.sizes='(max-width: 600px) 96px, 150px'; } visual.append(image); article.append(visual); }
    return article;
  }
  async function loadCatalog() { if(catalog) return catalog; if(!pending) pending=fetch('/data/news.json').then(response=> { if(!response.ok) throw Error('News unavailable'); return response.json(); }).then(items=> { if(!Array.isArray(items)) throw Error('Invalid news index'); catalog=items.filter(item=>validSlug(item.slug)&&typeof item.title==='string'); return catalog; }).catch(error=> { pending=null; throw error; }); return pending; }
  async function render() {
    if(!list) return;
    const version=JSON.stringify(state);
    const filtered=state.saved||state.category!=='all'||state.query||state.language!=='all';
    $('#featured').hidden=Boolean(filtered);
    $('#feed-title').textContent=state.saved?'稍后读':state.category==='all'?'最新动态':labels[state.category];
    $('#query').value=state.query; $('#language').value=state.language; $('#sort').value=state.sort;
    $$('.filter').forEach(tab=> { const active=tab.dataset.category===state.category; tab.classList.toggle('active',active); if(active) tab.setAttribute('aria-current','true'); else tab.removeAttribute('aria-current'); });
    $$('.main-nav>a').forEach(tab=> { const url=new URL(tab.href); const active=url.pathname==='/' && (state.saved?url.searchParams.get('saved')==='1':!url.searchParams.has('saved')&&(url.searchParams.get('category')||'all')===state.category); if(active) tab.setAttribute('aria-current','page'); else tab.removeAttribute('aria-current'); });
    $('#clear').hidden=!filtered&&state.sort==='newest';
    try {
      let items=await loadCatalog(); if(version!==JSON.stringify(state)) return;
      if(state.saved) items=items.filter(item=>saved.includes(item.slug));
      if(state.category!=='all') items=items.filter(item=>item.category===state.category);
      if(state.language!=='all') items=items.filter(item=>item.lang===state.language);
      const terms=state.query.toLocaleLowerCase().trim().split(/\s+/).filter(Boolean);
      if(terms.length) items=items.filter(item=>terms.every(term=>`${item.title} ${item.summary||''} ${item.source} ${labels[item.category]||''}`.toLocaleLowerCase().includes(term)));
      if(!filtered) items=items.filter(item=>!featured.includes(item.slug));
      const time=item=>Date.parse(item.published_at||item.first_seen)||0;
      items=[...items].sort((a,b)=>state.sort==='oldest'?time(a)-time(b):time(b)-time(a));
      list.replaceChildren(...items.slice(0,state.visible).map(row));
      $('#result-count').textContent=`${items.length} 条${state.saved?'收藏':'资讯'}`;
      $('#empty').hidden=items.length>0; $('#more').hidden=items.length<=state.visible; $('#feed-error').hidden=true; syncSaved();
    } catch {
      if(version!==JSON.stringify(state)) return;
      list.replaceChildren(...(!filtered?initial:[]));
      $('#feed-error').hidden=false; $('#result-count').textContent='索引暂不可用'; $('#more').hidden=true; $('#empty').hidden=true; syncSaved();
    }
  }
  syncSaved();
  if(!list) return;
  document.addEventListener('click',event=> { const tab=event.target.closest('a[data-category], .main-nav>a, .topic-list>a'); if(!tab||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey) return; const url=new URL(tab.href); if(url.pathname!=='/') return; event.preventDefault(); history.pushState(null,'',url.pathname+url.search); readLocation(); render(); });
  $('#query').addEventListener('input',()=> { state.query=$('#query').value.trim(); state.visible=18; updateURL(); render(); });
  $('#search').addEventListener('submit',event=> { event.preventDefault(); state.query=$('#query').value.trim(); state.visible=18; updateURL(); render(); });
  $('#language').addEventListener('change',()=> { state.language=$('#language').value; state.visible=18; updateURL(); render(); });
  $('#sort').addEventListener('change',()=> { state.sort=$('#sort').value; state.visible=18; updateURL(); render(); });
  $('#more').addEventListener('click',()=> { state.visible+=18; render(); });
  function clear() { state={category:'all',query:'',language:'all',sort:'newest',saved:false,visible:18}; updateURL(); render(); }
  $('#clear').addEventListener('click',clear); $('#reset').addEventListener('click',clear); $('#retry').addEventListener('click',()=>render());
  window.addEventListener('popstate',()=> { readLocation(); render(); });
  readLocation(); render();
})();
