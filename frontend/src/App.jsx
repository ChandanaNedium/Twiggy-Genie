import { useEffect, useMemo, useRef, useState } from 'react'
import { ChefHat, Send, ShoppingBag, Search, Clock3, ShieldCheck, Sparkles, Plus, Minus, Trash2, LogOut, Utensils, MapPin, CheckCircle2, Bot, UserRound, ArrowRight, RefreshCw } from 'lucide-react'
import './App.css'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const samplePrompts = [
  'Find something spicy under ₹300 that arrives in 30 minutes',
  'I am vegetarian and allergic to peanuts. Suggest dinner',
  'Show my cart and preview my order',
]

function App() {
  const [token, setToken] = useState(localStorage.getItem('twiggy_token') || '')
  const [profile, setProfile] = useState(null)
  const [authMode, setAuthMode] = useState('signup')
  const [auth, setAuth] = useState({ name: '', email: '', password: '', city: 'Bengaluru', diet: 'veg', allergens: 'peanut', budget: '500', address: '' })
  const [messages, setMessages] = useState([{ role: 'assistant', text: 'Hi! I’m Genie, your food-ordering assistant. Tell me what you feel like eating, and I’ll find options that respect your diet and allergies.' }])
  const [draft, setDraft] = useState('')
  const [cart, setCart] = useState({ items: [], total: 0 })
  const [orders, setOrders] = useState([])
  const [restaurants, setRestaurants] = useState([])
  const [menu, setMenu] = useState(null)
  const [menuFilter, setMenuFilter] = useState('all')
  const [profileDraft, setProfileDraft] = useState(null)
  const [profileSaved, setProfileSaved] = useState('')
  const [loading, setLoading] = useState(false)
  const [authError, setAuthError] = useState('')
  const [tab, setTab] = useState('chat')
  const [trace, setTrace] = useState([])
  const [confirmation, setConfirmation] = useState(false)
  const bottomRef = useRef(null)

  const headers = useMemo(() => ({ 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }), [token])
  async function request(path, options = {}) {
    const res = await fetch(`${API}${path}`, { ...options, headers: { ...headers, ...(options.headers || {}) } })
    const data = await res.json().catch(() => ({}))
    if (!res.ok) throw new Error(data.detail || data.message || 'Request failed')
    return data
  }
  async function refreshData() {
    if (!token) return
    try {
      const [me, c, r, o] = await Promise.all([request('/api/auth/me'), request('/api/cart'), request('/api/restaurants?open_only=true'), request('/api/orders')])
      setProfile(me); setCart(c); setRestaurants(r); setOrders(o)
    } catch (e) { if (e.message.toLowerCase().includes('token')) logout() }
  }
  useEffect(() => { if (token) refreshData() }, [token])
  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages, loading])

  async function submitAuth(e) {
    e.preventDefault(); setAuthError('')
    try {
      const body = { diet: auth.diet, allergens: auth.allergens.split(',').map(x => x.trim()).filter(Boolean), city: auth.city, budget: Number(auth.budget), address: auth.address || null }
      const payload = authMode === 'signup' ? { ...body, name: auth.name, email: auth.email, password: auth.password } : { email: auth.email, password: auth.password }
      const data = await fetch(`${API}/api/auth/${authMode}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) }).then(async r => { const d = await r.json(); if (!r.ok) throw new Error(d.detail || 'Unable to sign in'); return d })
      localStorage.setItem('twiggy_token', data.token); setToken(data.token); setProfile(data.user || null)
    } catch (e) { setAuthError(e.message) }
  }
  async function demoLogin() {
    setAuthError('')
    try {
      const data = await fetch(`${API}/api/eval/token`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ diet: auth.diet, allergens: auth.allergens.split(',').map(x => x.trim()).filter(Boolean), city: auth.city, budget: Number(auth.budget), address: auth.address || null }) }).then(async r => { const d = await r.json(); if (!r.ok) throw new Error(d.detail || 'Unable to create demo session'); return d })
      localStorage.setItem('twiggy_token', data.token); setToken(data.token)
    } catch (e) { setAuthError(e.message) }
  }
  function logout() { localStorage.removeItem('twiggy_token'); setToken(''); setProfile(null); setCart({ items: [], total: 0 }); setMessages([{ role: 'assistant', text: 'Welcome back! Sign in to continue ordering.' }]) }

  async function sendMessage(text = draft) {
    const content = text.trim(); if (!content || loading) return
    setDraft(''); setMessages(prev => [...prev, { role: 'user', text: content }, { role: 'assistant', text: '' }]); setLoading(true); setTrace([])
    try {
      const res = await fetch(`${API}/api/chat/stream?message=${encodeURIComponent(content)}`, { headers: { Authorization: `Bearer ${token}` } })
      if (!res.ok) { const d = await res.json().catch(() => ({})); throw new Error(d.detail || 'Genie could not process that request') }
      const reader = res.body.getReader(); const decoder = new TextDecoder(); let buffer = ''; let finalData = null
      while (true) {
        const { value, done } = await reader.read(); if (done) break
        buffer += decoder.decode(value, { stream: true }); const parts = buffer.split('\n\n'); buffer = parts.pop() || ''
        for (const part of parts) {
          const line = part.split('\n').find(x => x.startsWith('data: ')); if (!line) continue
          const event = JSON.parse(line.slice(6))
          if (event.delta) setMessages(prev => { const copy = [...prev]; copy[copy.length - 1] = { role: 'assistant', text: copy[copy.length - 1].text + event.delta }; return copy })
          if (event.done) finalData = event
        }
      }
      if (finalData) { setCart(finalData.cart); setTrace(finalData.tool_trace || []); setConfirmation(Boolean(finalData.needs_confirmation)) }
      else await refreshData()
    } catch (e) { setMessages(prev => [...prev.slice(0, -1), { role: 'assistant', text: `I hit a problem: ${e.message}` }]) }
    finally { setLoading(false); refreshData() }
  }
  async function addDish(id) { await sendMessage(`Add ${id} to my cart`) }
  async function removeDish(id) { try { const c = await request(`/api/cart/${id}`, { method: 'DELETE' }); setCart(c) } catch (e) { alert(e.message) } }
  async function changeQty(id, qty) { try { const c = await request(`/api/cart/${id}?quantity=${qty}`, { method: 'PATCH' }); setCart(c) } catch (e) { alert(e.message) } }
  async function checkout() { await sendMessage('Preview my order') }
  async function loadRestaurants() { setTab('explore'); setMenu(null); try { setRestaurants(await request('/api/restaurants?open_only=true')) } catch (e) { console.error(e) } }
  function editProfile() { setProfileDraft({ diet: profile?.profile?.diet || 'veg', allergens: (profile?.profile?.allergens || []).join(', '), city: profile?.profile?.city || 'Bengaluru', budget: profile?.profile?.budget || 500, address: profile?.profile?.address || '' }); setProfileSaved(''); setTab('profile') }
  async function saveProfile(e) { e.preventDefault(); try { const updated = await request('/api/auth/profile', { method:'PUT', body: JSON.stringify({ diet:profileDraft.diet, allergens:profileDraft.allergens.split(',').map(x=>x.trim()).filter(Boolean), city:profileDraft.city, budget:Number(profileDraft.budget), address:profileDraft.address || null }) }); setProfile(updated); setProfileSaved('Your food profile has been updated.'); await refreshData() } catch(err) { setProfileSaved(err.message) } }
  async function openMenu(id) { try { const data = await request('/api/restaurants/' + id + '/menu'); setMenu(data); setMenuFilter('all'); setTab('explore') } catch (e) { alert(e.message) } }
  async function addMenuDish(dish) { if (!dish.safe_for_profile) return; await sendMessage(`Add ${dish.id} to my cart`); setTab('chat') }

  if (!token) return <div className="auth-page"><div className="auth-art"><div className="brand"><span className="brand-icon"><ChefHat size={23}/></span><span>Twiggy <b>Genie</b></span></div><div className="auth-hero"><span className="eyebrow"><Sparkles size={14}/> FOOD, WITHOUT THE FRICTION</span><h1>Your cravings.<br/><em>Handled by AI.</em></h1><p>Chat naturally. Find the right food. Order safely. Genie takes care of the details.</p><div className="auth-pills"><span><ShieldCheck size={15}/> Allergy-aware</span><span><Clock3 size={15}/> ETA-aware</span><span><Bot size={15}/> AI-powered</span></div></div><div className="auth-bottom">A smarter way to order your next favourite meal.</div></div><div className="auth-panel"><form className="auth-card" onSubmit={submitAuth}><div className="mobile-brand"><ChefHat/> Twiggy Genie</div><span className="eyebrow">WELCOME TO TWIGGY</span><h2>{authMode === 'signup' ? 'Create your account' : 'Welcome back'}</h2><p className="muted">{authMode === 'signup' ? 'Set your food preferences once. Genie remembers the important bits.' : 'Sign in to continue your food journey.'}</p>{authMode === 'signup' && <label>Your name<input required value={auth.name} onChange={e => setAuth({...auth,name:e.target.value})} placeholder="Your name"/></label>}<label>Email address<input required type="email" value={auth.email} onChange={e => setAuth({...auth,email:e.target.value})} placeholder="you@example.com"/></label><label>Password<input required type="password" minLength="8" value={auth.password} onChange={e => setAuth({...auth,password:e.target.value})} placeholder="At least 8 characters"/></label>{authMode === 'signup' && <><div className="form-row"><label>City<select value={auth.city} onChange={e => setAuth({...auth,city:e.target.value})}>{['Bengaluru','Mumbai','Delhi','Hyderabad','Chennai','Pune'].map(c=><option key={c}>{c}</option>)}</select></label><label>Diet<select value={auth.diet} onChange={e => setAuth({...auth,diet:e.target.value})}><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></label></div><label>Allergens <small>(comma separated)</small><input value={auth.allergens} onChange={e => setAuth({...auth,allergens:e.target.value})} placeholder="peanut, dairy"/></label><div className="form-row"><label>Default budget (₹)<input type="number" min="1" value={auth.budget} onChange={e => setAuth({...auth,budget:e.target.value})}/></label><label>Delivery address<input value={auth.address} onChange={e => setAuth({...auth,address:e.target.value})} placeholder="Optional"/></label></div></>}{authError && <div className="error">{authError}</div>}<button className="primary full" type="submit">{authMode==='signup'?'Create account':'Sign in'} <ArrowRight size={17}/></button><button type="button" className="text-button full" onClick={demoLogin}>Try a demo session instead</button><p className="switch-auth">{authMode==='signup'?'Already have an account?':'New to Twiggy?'} <button type="button" onClick={()=>setAuthMode(authMode==='signup'?'login':'signup')}>{authMode==='signup'?'Sign in':'Create account'}</button></p></form></div></div>

  return <div className="app-shell"><aside className="sidebar"><div className="brand"><span className="brand-icon"><ChefHat size={22}/></span><span>Twiggy <b>Genie</b></span></div><div className="workspace-label">YOUR WORKSPACE</div><button className={`nav-link ${tab==='chat'?'active':''}`} onClick={()=>setTab('chat')}><Sparkles size={18}/> Genie chat</button><button className={`nav-link ${tab==='explore'?'active':''}`} onClick={loadRestaurants}><Search size={18}/> Explore food</button><button className={`nav-link ${tab==='orders'?'active':''}`} onClick={()=>setTab('orders')}><ShoppingBag size={18}/> Your orders <span className="nav-count">{orders.length}</span></button><button className={`nav-link ${tab==='profile'?'active':''}`} onClick={editProfile}><UserRound size={18}/> Food profile</button><div className="sidebar-spacer"/><div className="profile-mini"><div className="avatar"><UserRound size={18}/></div><div><b>{profile?.name || 'Food lover'}</b><small>{profile?.profile?.city || auth.city} · {profile?.profile?.diet || auth.diet}</small></div><button title="Sign out" onClick={logout}><LogOut size={16}/></button></div><div className="sidebar-foot">Powered by Twiggy Commerce API</div></aside>
  <main className="main-area"><header className="topbar"><div><span className="online-dot"/> Genie is ready <span className="top-divider">/</span> <span className="muted">{profile?.profile?.city || auth.city}</span></div><div className="top-actions"><span className="safe-tag"><ShieldCheck size={14}/> Safety checks on</span><button className="icon-button" onClick={refreshData} title="Refresh"><RefreshCw size={17}/></button></div></header>
  {tab==='chat' && <div className="chat-layout"><section className="chat-column"><div className="chat-heading"><div><span className="eyebrow">YOUR PERSONAL FOOD ASSISTANT</span><h1>What sounds good?</h1><p>Tell Genie what you’re craving. It’ll handle the searching and safety checks.</p></div><div className="genie-orb"><ChefHat size={30}/><span/></div></div><div className="messages">{messages.map((m,i)=><div className={`message-row ${m.role}`} key={i}><div className="message-avatar">{m.role==='assistant'?<Bot size={17}/>:<UserRound size={17}/>}</div><div className="message-content"><div className="message-name">{m.role==='assistant'?'Genie':'You'}</div><div className="bubble">{m.text ? <ReactMarkdown>{m.text}</ReactMarkdown> : (loading && i===messages.length-1 ? <span className="typing"><i/><i/><i/></span> : '')}</div></div></div>)}{loading && <div className="tool-working"><span className="pulse"/> Genie is checking your request…</div>}<div ref={bottomRef}/></div><div className="composer-wrap"><div className="suggestions">{samplePrompts.map(s=><button key={s} onClick={()=>sendMessage(s)}>{s}</button>)}</div><form className="composer" onSubmit={e=>{e.preventDefault();sendMessage()}}><input value={draft} onChange={e=>setDraft(e.target.value)} placeholder="Ask Genie to find or order something…" disabled={loading}/><button className="send-button" disabled={!draft.trim()||loading}><Send size={18}/></button></form><div className="composer-note"><ShieldCheck size={13}/> Genie checks every item against your diet and allergen profile before adding it.</div></div></section>
  <aside className="right-rail"><div className="rail-card cart-card"><div className="rail-title"><div><span className="eyebrow">YOUR SELECTION</span><h3>Live cart <span className="item-count">{cart.items?.reduce((a,x)=>a+x.quantity,0)||0}</span></h3></div><ShoppingBag size={19}/></div>{!cart.items?.length?<div className="empty-cart"><div className="empty-icon"><ShoppingBag size={22}/></div><b>Your cart is waiting</b><p>Ask Genie to find something delicious and add it here.</p></div>:<><div className="cart-items">{cart.items.map(item=><div className="cart-item" key={item.dish_id}><div className="food-dot">{item.veg_type==='veg'?'V':'•'}</div><div className="cart-item-info"><b>{item.name}</b><small>{item.restaurant}</small><div className="qty-control"><button onClick={()=>changeQty(item.dish_id,item.quantity-1)}><Minus size={12}/></button><span>{item.quantity}</span><button onClick={()=>changeQty(item.dish_id,item.quantity+1)}><Plus size={12}/></button><button className="remove" onClick={()=>removeDish(item.dish_id)}><Trash2 size={12}/></button></div></div><strong>₹{item.subtotal}</strong></div>)}</div><div className="cart-total"><span>Subtotal</span><b>₹{cart.total?.toFixed(0)}</b></div><button className="primary full" onClick={checkout}>Review order <ArrowRight size={16}/></button><p className="cart-hint">You’ll review everything before any order is placed.</p></>}</div>
  <div className="rail-card profile-card"><div className="rail-title"><h3>Your food profile</h3><ShieldCheck size={18}/></div><div className="profile-row"><span>Diet</span><b>{profile?.profile?.diet || auth.diet}</b></div><div className="profile-row"><span>Allergens</span><b>{(profile?.profile?.allergens || auth.allergens.split(',').filter(Boolean)).join(', ') || 'None added'}</b></div><div className="profile-row"><span>Budget</span><b>₹{profile?.profile?.budget || auth.budget}</b></div><div className="profile-row"><span>City</span><b>{profile?.profile?.city || auth.city}</b></div><div className="profile-safe"><CheckCircle2 size={15}/> These restrictions are enforced by the backend.</div></div>
  {trace.length>0 && <div className="rail-card trace-card"><div className="rail-title"><h3>Tool activity</h3><span className="live-label">LIVE</span></div>{trace.map((t,i)=><div className="trace-row" key={i}><span className="trace-check"><CheckCircle2 size={14}/></span><div><b>{t.tool}</b><small>{t.detail}</small></div></div>)}</div>}</aside></div>}
  {tab==='explore' && <section className="content-page"><div className="page-heading"><span className="eyebrow">DISCOVER YOUR NEXT MEAL</span><h1>{menu ? menu.restaurant.name : 'Restaurants near you'}</h1><p>{menu ? menu.restaurant.description : `Open restaurants in ${profile?.profile?.city || auth.city}, ranked by rating.`}</p>{menu && <button className="text-button" onClick={()=>setMenu(null)}>← Back to restaurants</button>}</div>{menu ? <><div className="menu-filter"><button className={menuFilter==='all'?'selected':''} onClick={()=>setMenuFilter('all')}>All dishes</button><button className={menuFilter==='veg'?'selected':''} onClick={()=>setMenuFilter('veg')}>Vegetarian</button><button className={menuFilter==='safe'?'selected':''} onClick={()=>setMenuFilter('safe')}>Safe for my profile</button></div><div className="dish-grid">{menu.dishes.filter(d=>menuFilter==='all'||(menuFilter==='veg'?d.veg_type==='veg':d.safe_for_profile)).map(d=><article className="dish-card" key={d.id}><div className="dish-art"><Utensils size={23}/><span className={d.veg_type==='veg'?'veg-mark':'nonveg-mark'}>{d.veg_type==='veg'?'VEG':'NON-VEG'}</span></div><div className="dish-body"><div className="restaurant-meta"><span>★ {d.rating}</span><span>Spice {d.spice_level}/5</span></div><h3>{d.name}</h3><p>₹{d.price} · {d.prep_minutes} min prep</p>{!d.safe_for_profile && <small className="unsafe-note">Not suitable for your current profile</small>}<button className="primary full" disabled={!d.safe_for_profile} onClick={()=>addMenuDish(d)}>{d.safe_for_profile?'Add to cart':'Unavailable for your profile'} <Plus size={15}/></button></div></article>)}</div></> : <div className="restaurant-grid">{restaurants.map(r=><article className="restaurant-card" key={r.id}><div className="restaurant-art"><Utensils size={30}/><span>{r.cuisine}</span></div><div className="restaurant-body"><div className="restaurant-meta"><span>★ {r.rating}</span><span><Clock3 size={13}/> {r.delivery_eta_minutes} min</span></div><h3>{r.name}</h3><p>{r.description}</p><div className="restaurant-bottom"><span>{r.is_open?'Open now':'Closed'}</span><button onClick={()=>openMenu(r.id)}>View menu <ArrowRight size={14}/></button></div></div></article>)}</div>} </section>}
  {tab==='profile' && profileDraft && <section className="content-page"><div className="page-heading"><span className="eyebrow">PERSONALIZATION & SAFETY</span><h1>Your food profile</h1><p>Keep your dietary preferences and delivery details up to date.</p></div><form className="profile-edit-card" onSubmit={saveProfile}><label>Diet preference<select value={profileDraft.diet} onChange={e=>setProfileDraft({...profileDraft,diet:e.target.value})}><option value="veg">Vegetarian</option><option value="jain">Jain</option><option value="eggetarian">Eggetarian</option><option value="nonveg">Non-vegetarian</option></select></label><label>Allergens <small>Comma separated</small><input value={profileDraft.allergens} onChange={e=>setProfileDraft({...profileDraft,allergens:e.target.value})} placeholder="peanut, dairy"/></label><div className="form-row"><label>City<input value={profileDraft.city} onChange={e=>setProfileDraft({...profileDraft,city:e.target.value})} required/></label><label>Default budget (₹)<input type="number" min="1" value={profileDraft.budget} onChange={e=>setProfileDraft({...profileDraft,budget:e.target.value})} required/></label></div><label>Delivery address<input value={profileDraft.address} onChange={e=>setProfileDraft({...profileDraft,address:e.target.value})} placeholder="Add your delivery address"/></label>{profileSaved && <div className="profile-feedback">{profileSaved}</div>}<button className="primary" type="submit">Save profile <CheckCircle2 size={16}/></button><p className="cart-hint">Changes are enforced by the backend during recommendations, cart additions and checkout.</p></form></section>}
  {tab==='orders' && <section className="content-page"><div className="page-heading"><span className="eyebrow">YOUR ORDER HISTORY</span><h1>Orders</h1><p>Track your food from kitchen to doorstep.</p></div>{orders.length===0?<div className="empty-state"><ShoppingBag size={30}/><h3>No orders yet</h3><p>Your next favourite meal is just a chat away.</p><button className="primary" onClick={()=>setTab('chat')}>Chat with Genie</button></div>:<div className="orders-list">{orders.map(o=><article className="order-card" key={o.order_id}><div><b>{o.order_id}</b><small>{o.items?.map(x=>x.name+' × '+x.quantity).join(', ')}</small></div><div className="order-status">{o.status}</div><strong>₹{o.total}</strong><button onClick={async()=>{const d=await request('/api/orders/'+o.order_id);alert(d.order_id+'\nStatus: '+d.status+'\nETA: '+d.delivery_eta_minutes+' min')}}>Track</button></article>)}</div>}</section>}
  </main></div>
}
export default App
