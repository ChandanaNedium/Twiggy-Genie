import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import {
  ChefHat,
  Send,
  ShoppingBag,
  Search,
  Clock3,
  ShieldCheck,
  Sparkles,
  Plus,
  Minus,
  Trash2,
  LogOut,
  Utensils,
  CheckCircle2,
  Bot,
  UserRound,
  ArrowRight,
  RefreshCw,
  XCircle,
  RotateCcw,
} from 'lucide-react'
import './App.css'

const API = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'
const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']
const ALLERGEN_LIST = ['peanut', 'dairy', 'egg', 'shellfish', 'soy', 'gluten', 'tree_nut']
const ORDER_STAGES = ['PLACED', 'ACCEPTED', 'PREPARING', 'OUT_FOR_DELIVERY', 'DELIVERED']
const INITIAL_MESSAGE = {
  role: 'assistant',
  text: 'Hi! I’m Genie, your food-ordering assistant. Ask me for dishes, browse restaurants, update your profile, manage your cart, or track orders — everything respects your diet and allergies.',
  items: [],
  quickReplies: [
    'Find something spicy under ₹300 that arrives in 30 minutes',
    'Show top restaurants',
    'What can you do?',
  ],
  needsConfirmation: false,
}

const samplePrompts = [
  'Find something spicy under ₹300 that arrives in 30 minutes',
  'Show top restaurants',
  'Desserts under ₹150',
  'Show my cart and preview my order',
]

function App() {
  const [token, setToken] = useState(localStorage.getItem('twiggy_token') || '')
  const [profile, setProfile] = useState(null)
  const [authMode, setAuthMode] = useState('signup')
  const [auth, setAuth] = useState({
    name: '',
    email: '',
    password: '',
    city: 'Bengaluru',
    diet: 'veg',
    allergens: 'peanut',
    budget: '500',
    address: '',
  })
  const [messages, setMessages] = useState([INITIAL_MESSAGE])
  const [draft, setDraft] = useState('')
  const [cart, setCart] = useState({ items: [], total: 0 })
  const [cartError, setCartError] = useState('')
  const [orders, setOrders] = useState([])
  const [trackedOrder, setTrackedOrder] = useState(null)
  const [orderNotice, setOrderNotice] = useState('')
  const [restaurants, setRestaurants] = useState([])
  const [restaurantSearch, setRestaurantSearch] = useState('')
  const [cuisineFilter, setCuisineFilter] = useState('All')
  const [menu, setMenu] = useState(null)
  const [menuFilter, setMenuFilter] = useState('all')
  const [menuSearch, setMenuSearch] = useState('')
  const [menuNotice, setMenuNotice] = useState('')
  const [conflictDish, setConflictDish] = useState(null)
  const [profileDraft, setProfileDraft] = useState(null)
  const [profileSaved, setProfileSaved] = useState('')
  const [loading, setLoading] = useState(false)
  const [authError, setAuthError] = useState('')
  const [tab, setTab] = useState('chat')
  const [trace, setTrace] = useState([])
  const bottomRef = useRef(null)

  const headers = useMemo(
    () => ({ 'Content-Type': 'application/json', Authorization: `Bearer ${token}` }),
    [token],
  )

  const request = useCallback(
    async (path, options = {}) => {
      const res = await fetch(`${API}${path}`, {
        ...options,
        headers: { ...headers, ...(options.headers || {}) },
      })
      const data = await res.json().catch(() => ({}))
      if (!res.ok) throw new Error(data.detail || data.message || 'Request failed')
      return data
    },
    [headers],
  )

  const logout = useCallback(() => {
    localStorage.removeItem('twiggy_token')
    setToken('')
    setProfile(null)
    setCart({ items: [], total: 0 })
    setOrders([])
    setTrackedOrder(null)
    setMenu(null)
    setMessages([{ ...INITIAL_MESSAGE, text: 'Welcome back! Sign in to continue ordering.' }])
  }, [])

  const refreshData = useCallback(async () => {
    if (!token) return
    try {
      const [me, c, r, o] = await Promise.all([
        request('/api/auth/me'),
        request('/api/cart'),
        request('/api/restaurants?open_only=true'),
        request('/api/orders'),
      ])
      setProfile(me)
      setCart(c)
      setRestaurants(r)
      setOrders(o)
    } catch (e) {
      if (e.message.toLowerCase().includes('token')) logout()
    }
  }, [token, request, logout])

  useEffect(() => {
    if (!token) return
    let active = true
    Promise.all([
      request('/api/auth/me'),
      request('/api/cart'),
      request('/api/restaurants?open_only=true'),
      request('/api/orders'),
    ])
      .then(([me, c, r, o]) => {
        if (!active) return
        setProfile(me)
        setCart(c)
        setRestaurants(r)
        setOrders(o)
      })
      .catch((e) => {
        if (active && e.message.toLowerCase().includes('token')) logout()
      })
    return () => {
      active = false
    }
  }, [token, request, logout])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  async function submitAuth(e) {
    e.preventDefault()
    setAuthError('')
    try {
      const body = {
        diet: auth.diet,
        allergens: auth.allergens
          .split(',')
          .map((x) => x.trim())
          .filter(Boolean),
        city: auth.city,
        budget: Number(auth.budget),
        address: auth.address || null,
      }
      const payload =
        authMode === 'signup'
          ? { ...body, name: auth.name, email: auth.email, password: auth.password }
          : { email: auth.email, password: auth.password }
      const res = await fetch(`${API}/api/auth/${authMode}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Unable to sign in')
      localStorage.setItem('twiggy_token', data.token)
      setToken(data.token)
      setProfile(data.user || null)
    } catch (e) {
      setAuthError(e.message)
    }
  }

  async function demoLogin() {
    setAuthError('')
    try {
      const res = await fetch(`${API}/api/eval/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          diet: auth.diet,
          allergens: auth.allergens
            .split(',')
            .map((x) => x.trim())
            .filter(Boolean),
          city: auth.city,
          budget: Number(auth.budget),
          address: auth.address || null,
        }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || 'Unable to create demo session')
      localStorage.setItem('twiggy_token', data.token)
      setToken(data.token)
    } catch (e) {
      setAuthError(e.message)
    }
  }

  async function sendMessage(text = draft) {
    const content = text.trim()
    if (!content || loading) return
    setTab('chat')
    setDraft('')
    setCartError('')
    setMessages((prev) => [
      ...prev,
      { role: 'user', text: content },
      { role: 'assistant', text: '', items: [], quickReplies: [], needsConfirmation: false },
    ])
    setLoading(true)
    setTrace([])
    try {
      const res = await fetch(`${API}/api/chat/stream?message=${encodeURIComponent(content)}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!res.ok) {
        const d = await res.json().catch(() => ({}))
        throw new Error(d.detail || 'Genie could not process that request')
      }
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let finalData = null
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const parts = buffer.split('\n\n')
        buffer = parts.pop() || ''
        for (const part of parts) {
          const line = part.split('\n').find((x) => x.startsWith('data: '))
          if (!line) continue
          const event = JSON.parse(line.slice(6))
          if (event.delta) {
            setMessages((prev) => {
              const copy = [...prev]
              const last = copy[copy.length - 1]
              copy[copy.length - 1] = { ...last, text: last.text + event.delta }
              return copy
            })
          }
          if (event.done) finalData = event
        }
      }
      if (finalData) {
        setCart(finalData.cart)
        setTrace(finalData.tool_trace || [])
        setMessages((prev) => {
          const copy = [...prev]
          const last = copy[copy.length - 1]
          copy[copy.length - 1] = {
            ...last,
            items: finalData.items || [],
            quickReplies: finalData.quick_replies || [],
            needsConfirmation: Boolean(finalData.needs_confirmation),
          }
          return copy
        })
      }
    } catch (e) {
      setMessages((prev) => [
        ...prev.slice(0, -1),
        {
          role: 'assistant',
          text: `I hit a problem: ${e.message}`,
          items: [],
          quickReplies: [],
          needsConfirmation: false,
        },
      ])
    } finally {
      setLoading(false)
      refreshData()
    }
  }

  async function quickAddFromChat(item) {
    const id = item.id || item.dish_id
    if (!id) return
    setCartError('')
    try {
      const data = await request('/api/cart/add', {
        method: 'POST',
        body: JSON.stringify({ dish_id: id, quantity: 1 }),
      })
      setCart(data.cart)
      setTrace([{ tool: 'add_to_cart', status: 'success', detail: `${item.name} × 1` }])
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: `Added **${item.name}** from **${item.restaurant}** to your cart.`,
          items: [],
          quickReplies: ['Show my cart', 'Preview my order'],
          needsConfirmation: false,
        },
      ])
    } catch (e) {
      if (e.message.toLowerCase().includes('one restaurant')) {
        await sendMessage(`Add ${id} to my cart`)
      } else {
        setCartError(e.message)
      }
    }
  }

  async function removeDish(id) {
    setCartError('')
    try {
      const c = await request(`/api/cart/${id}`, { method: 'DELETE' })
      setCart(c)
    } catch (e) {
      setCartError(e.message)
    }
  }

  async function changeQty(id, qty) {
    setCartError('')
    try {
      const c = await request(`/api/cart/${id}?quantity=${qty}`, { method: 'PATCH' })
      setCart(c)
    } catch (e) {
      setCartError(e.message)
    }
  }

  async function clearCart() {
    setCartError('')
    try {
      const c = await request('/api/cart', { method: 'DELETE' })
      setCart(c)
    } catch (e) {
      setCartError(e.message)
    }
  }

  async function checkout() {
    await sendMessage('Preview my order')
  }

  async function loadRestaurants() {
    setTab('explore')
    setMenu(null)
    setMenuNotice('')
    setConflictDish(null)
    try {
      setRestaurants(await request('/api/restaurants?open_only=true'))
    } catch (e) {
      console.error(e)
    }
  }

  function editProfile() {
    setProfileDraft({
      diet: profile?.profile?.diet || 'veg',
      allergens: (profile?.profile?.allergens || []).join(', '),
      city: profile?.profile?.city || 'Bengaluru',
      budget: profile?.profile?.budget || 500,
      address: profile?.profile?.address || '',
    })
    setProfileSaved('')
    setTab('profile')
  }

  async function saveProfile(e) {
    e.preventDefault()
    try {
      const updated = await request('/api/auth/profile', {
        method: 'PUT',
        body: JSON.stringify({
          diet: profileDraft.diet,
          allergens: profileDraft.allergens
            .split(',')
            .map((x) => x.trim())
            .filter(Boolean),
          city: profileDraft.city,
          budget: Number(profileDraft.budget),
          address: profileDraft.address || null,
        }),
      })
      setProfile(updated)
      setProfileSaved('Your food profile has been updated.')
      await refreshData()
    } catch (err) {
      setProfileSaved(err.message)
    }
  }

  function toggleAllergenChip(allergen) {
    if (!profileDraft) return
    const current = profileDraft.allergens
      .split(',')
      .map((x) => x.trim().toLowerCase())
      .filter(Boolean)
    const next = current.includes(allergen)
      ? current.filter((x) => x !== allergen)
      : [...current, allergen]
    setProfileDraft({ ...profileDraft, allergens: next.join(', ') })
  }

  async function openMenu(id) {
    setMenuNotice('')
    setMenuSearch('')
    setConflictDish(null)
    try {
      const data = await request('/api/restaurants/' + id + '/menu')
      setMenu(data)
      setMenuFilter('all')
      setTab('explore')
    } catch (e) {
      setMenuNotice(e.message)
    }
  }

  async function addMenuDish(dish) {
    if (!dish.safe_for_profile) return
    setMenuNotice('')
    setConflictDish(null)
    try {
      const res = await request('/api/cart/add', {
        method: 'POST',
        body: JSON.stringify({ dish_id: dish.id, quantity: 1 }),
      })
      setCart(res.cart)
      setMenuNotice(`Added ${dish.name} to your cart.`)
    } catch (e) {
      if (e.message.toLowerCase().includes('one restaurant')) {
        setConflictDish(dish)
      } else {
        setMenuNotice(e.message)
      }
    }
  }

  async function clearAndAddMenuDish() {
    if (!conflictDish) return
    try {
      await request('/api/cart', { method: 'DELETE' })
      const res = await request('/api/cart/add', {
        method: 'POST',
        body: JSON.stringify({ dish_id: conflictDish.id, quantity: 1 }),
      })
      setCart(res.cart)
      setMenuNotice(`Switched restaurant and added ${conflictDish.name} to your cart.`)
      setConflictDish(null)
    } catch (e) {
      setMenuNotice(e.message)
    }
  }

  async function trackOrderDetail(oid) {
    setOrderNotice('')
    try {
      const detail = await request(`/api/orders/${oid}`)
      setTrackedOrder(detail)
    } catch (e) {
      setOrderNotice(e.message)
    }
  }

  async function simulateOrderStep(oid) {
    setOrderNotice('')
    try {
      const updated = await request(`/api/orders/${oid}/simulate`, { method: 'POST' })
      await refreshData()
      const detail = await request(`/api/orders/${oid}`)
      setTrackedOrder(detail)
      setOrderNotice(`Order ${oid} advanced to ${updated.status}.`)
    } catch (e) {
      setOrderNotice(e.message)
    }
  }

  async function cancelOrderAction(oid) {
    setOrderNotice('')
    try {
      await request(`/api/orders/${oid}/cancel`, { method: 'POST' })
      await refreshData()
      const detail = await request(`/api/orders/${oid}`)
      setTrackedOrder(detail)
      setOrderNotice(`Order ${oid} has been cancelled.`)
    } catch (e) {
      setOrderNotice(e.message)
    }
  }

  const cuisines = useMemo(
    () => ['All', ...Array.from(new Set(restaurants.map((r) => r.cuisine).filter(Boolean))).sort()],
    [restaurants],
  )

  const filteredRestaurants = useMemo(() => {
    const q = restaurantSearch.trim().toLowerCase()
    return restaurants.filter((r) => {
      if (cuisineFilter !== 'All' && r.cuisine !== cuisineFilter) return false
      if (!q) return true
      return (
        r.name.toLowerCase().includes(q) ||
        (r.cuisine || '').toLowerCase().includes(q) ||
        (r.description || '').toLowerCase().includes(q)
      )
    })
  }, [restaurants, restaurantSearch, cuisineFilter])

  const filteredMenuDishes = useMemo(() => {
    if (!menu) return []
    const q = menuSearch.trim().toLowerCase()
    return menu.dishes.filter((d) => {
      if (menuFilter === 'veg' && d.veg_type !== 'veg') return false
      if (menuFilter === 'jain' && !d.jain_friendly) return false
      if (menuFilter === 'safe' && !d.safe_for_profile) return false
      if (q && !d.name.toLowerCase().includes(q)) return false
      return true
    })
  }, [menu, menuFilter, menuSearch])

  const totalCartCount = cart.items?.reduce((a, x) => a + x.quantity, 0) || 0

  if (!token) {
    return (
      <div className="auth-page">
        <div className="auth-art">
          <div className="brand">
            <span className="brand-icon">
              <ChefHat size={23} />
            </span>
            <span>
              Twiggy <b>Genie</b>
            </span>
          </div>
          <div className="auth-hero">
            <span className="eyebrow">
              <Sparkles size={14} /> FOOD, WITHOUT THE FRICTION
            </span>
            <h1>
              Your cravings.
              <br />
              <em>Handled by AI.</em>
            </h1>
            <p>
              Chat naturally. Find the right food. Order safely. Genie takes care of the details.
            </p>
            <div className="auth-pills">
              <span>
                <ShieldCheck size={15} /> Allergy-aware
              </span>
              <span>
                <Clock3 size={15} /> ETA-aware
              </span>
              <span>
                <Bot size={15} /> AI-powered
              </span>
            </div>
          </div>
          <div className="auth-bottom">A smarter way to order your next favourite meal.</div>
        </div>
        <div className="auth-panel">
          <form className="auth-card" onSubmit={submitAuth}>
            <div className="mobile-brand">
              <ChefHat /> Twiggy Genie
            </div>
            <span className="eyebrow">WELCOME TO TWIGGY</span>
            <h2>{authMode === 'signup' ? 'Create your account' : 'Welcome back'}</h2>
            <p className="muted">
              {authMode === 'signup'
                ? 'Set your food preferences once. Genie remembers the important bits.'
                : 'Sign in to continue your food journey.'}
            </p>
            {authMode === 'signup' && (
              <label>
                Your name
                <input
                  required
                  value={auth.name}
                  onChange={(e) => setAuth({ ...auth, name: e.target.value })}
                  placeholder="Your name"
                />
              </label>
            )}
            <label>
              Email address
              <input
                required
                type="email"
                value={auth.email}
                onChange={(e) => setAuth({ ...auth, email: e.target.value })}
                placeholder="you@example.com"
              />
            </label>
            <label>
              Password
              <input
                required
                type="password"
                minLength="8"
                value={auth.password}
                onChange={(e) => setAuth({ ...auth, password: e.target.value })}
                placeholder="At least 8 characters"
              />
            </label>
            {authMode === 'signup' && (
              <>
                <div className="form-row">
                  <label>
                    City
                    <select
                      value={auth.city}
                      onChange={(e) => setAuth({ ...auth, city: e.target.value })}
                    >
                      {CITIES.map((c) => (
                        <option key={c}>{c}</option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Diet
                    <select
                      value={auth.diet}
                      onChange={(e) => setAuth({ ...auth, diet: e.target.value })}
                    >
                      <option value="veg">Vegetarian</option>
                      <option value="jain">Jain</option>
                      <option value="eggetarian">Eggetarian</option>
                      <option value="nonveg">Non-vegetarian</option>
                    </select>
                  </label>
                </div>
                <label>
                  Allergens <small>(comma separated)</small>
                  <input
                    value={auth.allergens}
                    onChange={(e) => setAuth({ ...auth, allergens: e.target.value })}
                    placeholder="peanut, dairy"
                  />
                </label>
                <div className="form-row">
                  <label>
                    Default budget (₹)
                    <input
                      type="number"
                      min="1"
                      value={auth.budget}
                      onChange={(e) => setAuth({ ...auth, budget: e.target.value })}
                    />
                  </label>
                  <label>
                    Delivery address
                    <input
                      value={auth.address}
                      onChange={(e) => setAuth({ ...auth, address: e.target.value })}
                      placeholder="Optional"
                    />
                  </label>
                </div>
              </>
            )}
            {authError && <div className="error">{authError}</div>}
            <button className="primary full" type="submit">
              {authMode === 'signup' ? 'Create account' : 'Sign in'} <ArrowRight size={17} />
            </button>
            <button type="button" className="text-button full" onClick={demoLogin}>
              Try a demo session instead
            </button>
            <p className="switch-auth">
              {authMode === 'signup' ? 'Already have an account?' : 'New to Twiggy?'}{' '}
              <button
                type="button"
                onClick={() => setAuthMode(authMode === 'signup' ? 'login' : 'signup')}
              >
                {authMode === 'signup' ? 'Sign in' : 'Create account'}
              </button>
            </p>
          </form>
        </div>
      </div>
    )
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-icon">
            <ChefHat size={22} />
          </span>
          <span>
            Twiggy <b>Genie</b>
          </span>
        </div>
        <div className="workspace-label">YOUR WORKSPACE</div>
        <button className={`nav-link ${tab === 'chat' ? 'active' : ''}`} onClick={() => setTab('chat')}>
          <Sparkles size={18} /> Genie chat
          {totalCartCount > 0 && <span className="nav-count">{totalCartCount}</span>}
        </button>
        <button className={`nav-link ${tab === 'explore' ? 'active' : ''}`} onClick={loadRestaurants}>
          <Search size={18} /> Explore food
        </button>
        <button className={`nav-link ${tab === 'orders' ? 'active' : ''}`} onClick={() => setTab('orders')}>
          <ShoppingBag size={18} /> Your orders <span className="nav-count">{orders.length}</span>
        </button>
        <button className={`nav-link ${tab === 'profile' ? 'active' : ''}`} onClick={editProfile}>
          <UserRound size={18} /> Food profile
        </button>
        <div className="sidebar-spacer" />
        <div className="profile-mini">
          <div className="avatar">
            <UserRound size={18} />
          </div>
          <div>
            <b>{profile?.name || 'Food lover'}</b>
            <small>
              {profile?.profile?.city || auth.city} · {profile?.profile?.diet || auth.diet}
            </small>
          </div>
          <button title="Sign out" onClick={logout}>
            <LogOut size={16} />
          </button>
        </div>
        <div className="sidebar-foot">Powered by Twiggy Commerce API</div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div>
            <span className="online-dot" /> Genie is ready <span className="top-divider">/</span>{' '}
            <span className="muted">{profile?.profile?.city || auth.city}</span>
          </div>
          <div className="top-actions">
            {totalCartCount > 0 && tab !== 'chat' && (
              <button className="cart-pill-btn" onClick={() => setTab('chat')}>
                <ShoppingBag size={13} /> Cart ({totalCartCount}) · ₹{cart.total?.toFixed(0)}
              </button>
            )}
            <span className="safe-tag">
              <ShieldCheck size={14} /> Safety checks on
            </span>
            <button className="icon-button" onClick={refreshData} title="Refresh">
              <RefreshCw size={17} />
            </button>
          </div>
        </header>

        {tab === 'chat' && (
          <div className="chat-layout">
            <section className="chat-column">
              <div className="chat-heading">
                <div>
                  <span className="eyebrow">YOUR PERSONAL FOOD ASSISTANT</span>
                  <h1>What sounds good?</h1>
                  <p>
                    Tell Genie what you’re craving, ask to browse restaurants, manage your cart, or
                    track orders.
                  </p>
                </div>
                <div className="chat-head-actions">
                  <button
                    className="reset-chat-btn"
                    onClick={() => {
                      setMessages([INITIAL_MESSAGE])
                      setTrace([])
                    }}
                    title="Reset chat display"
                  >
                    <RotateCcw size={14} /> New chat
                  </button>
                  <div className="genie-orb">
                    <ChefHat size={30} />
                    <span />
                  </div>
                </div>
              </div>

              <div className="messages">
                {messages.map((m, i) => {
                  const isLast = i === messages.length - 1
                  const showDishCards =
                    m.role === 'assistant' &&
                    Array.isArray(m.items) &&
                    m.items.length > 0 &&
                    !m.needsConfirmation &&
                    m.items.some((x) => x.restaurant && x.eta_minutes !== undefined && x.rating !== undefined)
                  return (
                    <div className={`message-row ${m.role}`} key={i}>
                      <div className="message-avatar">
                        {m.role === 'assistant' ? <Bot size={17} /> : <UserRound size={17} />}
                      </div>
                      <div className="message-content">
                        <div className="message-name">{m.role === 'assistant' ? 'Genie' : 'You'}</div>
                        <div className="bubble">
                          {m.text ? (
                            <ReactMarkdown>{m.text}</ReactMarkdown>
                          ) : loading && isLast ? (
                            <span className="typing">
                              <i />
                              <i />
                              <i />
                            </span>
                          ) : (
                            ''
                          )}
                        </div>
                        {showDishCards && (
                          <div className="chat-dish-list">
                            {m.items.map((item) => (
                              <div className="chat-dish-card" key={item.id}>
                                <div className="chat-dish-main">
                                  <div className="chat-dish-top">
                                    <span className={item.veg_type === 'veg' ? 'veg-dot' : 'nonveg-dot'}>
                                      {item.veg_type === 'veg' ? 'VEG' : 'NON-VEG'}
                                    </span>
                                    <b>{item.name}</b>
                                  </div>
                                  <small>
                                    {item.restaurant} · {item.cuisine} · {item.eta_minutes} min · ★{' '}
                                    {item.rating} · Spice {item.spice_level}/5
                                  </small>
                                </div>
                                <div className="chat-dish-cta">
                                  <strong>₹{item.price}</strong>
                                  <button onClick={() => quickAddFromChat(item)} disabled={loading}>
                                    <Plus size={13} /> Add
                                  </button>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                        {m.role === 'assistant' &&
                          isLast &&
                          !loading &&
                          Array.isArray(m.quickReplies) &&
                          m.quickReplies.length > 0 && (
                            <div className="quick-replies">
                              {m.quickReplies.map((qr) => (
                                <button
                                  key={qr}
                                  className={
                                    qr === 'YES' || qr.startsWith('Confirm') || qr === 'I confirm the amount'
                                      ? 'qr-primary'
                                      : ''
                                  }
                                  onClick={() => sendMessage(qr)}
                                >
                                  {qr}
                                </button>
                              ))}
                            </div>
                          )}
                      </div>
                    </div>
                  )
                })}
                {loading && (
                  <div className="tool-working">
                    <span className="pulse" /> Genie is checking your request…
                  </div>
                )}
                <div ref={bottomRef} />
              </div>

              <div className="composer-wrap">
                <div className="suggestions">
                  {samplePrompts.map((s) => (
                    <button key={s} onClick={() => sendMessage(s)}>
                      {s}
                    </button>
                  ))}
                </div>
                <form
                  className="composer"
                  onSubmit={(e) => {
                    e.preventDefault()
                    sendMessage()
                  }}
                >
                  <input
                    value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    placeholder="Ask Genie anything — find food, browse menus, update profile, or order…"
                    disabled={loading}
                  />
                  <button className="send-button" disabled={!draft.trim() || loading}>
                    <Send size={18} />
                  </button>
                </form>
                <div className="composer-note">
                  <ShieldCheck size={13} /> Genie checks every item against your diet and allergen
                  profile before adding it.
                </div>
              </div>
            </section>

            <aside className="right-rail">
              <div className="rail-card cart-card">
                <div className="rail-title">
                  <div>
                    <span className="eyebrow">YOUR SELECTION</span>
                    <h3>
                      Live cart <span className="item-count">{totalCartCount}</span>
                    </h3>
                  </div>
                  {cart.items?.length > 0 ? (
                    <button className="clear-cart-btn" onClick={clearCart} title="Clear cart">
                      Clear
                    </button>
                  ) : (
                    <ShoppingBag size={19} />
                  )}
                </div>
                {cartError && <div className="error">{cartError}</div>}
                {!cart.items?.length ? (
                  <div className="empty-cart">
                    <div className="empty-icon">
                      <ShoppingBag size={22} />
                    </div>
                    <b>Your cart is waiting</b>
                    <p>Ask Genie to find something delicious and add it here.</p>
                  </div>
                ) : (
                  <>
                    <div className="cart-items">
                      {cart.items.map((item) => (
                        <div className="cart-item" key={item.dish_id}>
                          <div className="food-dot">{item.veg_type === 'veg' ? 'V' : '•'}</div>
                          <div className="cart-item-info">
                            <b>{item.name}</b>
                            <small>{item.restaurant}</small>
                            <div className="qty-control">
                              <button onClick={() => changeQty(item.dish_id, item.quantity - 1)}>
                                <Minus size={12} />
                              </button>
                              <span>{item.quantity}</span>
                              <button onClick={() => changeQty(item.dish_id, item.quantity + 1)}>
                                <Plus size={12} />
                              </button>
                              <button className="remove" onClick={() => removeDish(item.dish_id)}>
                                <Trash2 size={12} />
                              </button>
                            </div>
                          </div>
                          <strong>₹{item.subtotal}</strong>
                        </div>
                      ))}
                    </div>
                    <div className="cart-total">
                      <span>Subtotal</span>
                      <b>₹{cart.total?.toFixed(0)}</b>
                    </div>
                    <button className="primary full" onClick={checkout}>
                      Review order <ArrowRight size={16} />
                    </button>
                    <p className="cart-hint">You’ll review everything before any order is placed.</p>
                  </>
                )}
              </div>

              <div className="rail-card profile-card">
                <div className="rail-title">
                  <h3>Your food profile</h3>
                  <ShieldCheck size={18} />
                </div>
                <div className="profile-row">
                  <span>Diet</span>
                  <b>{profile?.profile?.diet || auth.diet}</b>
                </div>
                <div className="profile-row">
                  <span>Allergens</span>
                  <b>
                    {(profile?.profile?.allergens || auth.allergens.split(',').filter(Boolean)).join(
                      ', ',
                    ) || 'None added'}
                  </b>
                </div>
                <div className="profile-row">
                  <span>Budget</span>
                  <b>₹{profile?.profile?.budget || auth.budget}</b>
                </div>
                <div className="profile-row">
                  <span>City</span>
                  <b>{profile?.profile?.city || auth.city}</b>
                </div>
                <div className="profile-safe">
                  <CheckCircle2 size={15} /> These restrictions are enforced by the backend.
                </div>
              </div>

              {trace.length > 0 && (
                <div className="rail-card trace-card">
                  <div className="rail-title">
                    <h3>Tool activity</h3>
                    <span className="live-label">LIVE</span>
                  </div>
                  {trace.map((t, i) => (
                    <div className="trace-row" key={i}>
                      <span className="trace-check">
                        <CheckCircle2 size={14} />
                      </span>
                      <div>
                        <b>{t.tool}</b>
                        <small>{t.detail}</small>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </aside>
          </div>
        )}

        {tab === 'explore' && (
          <section className="content-page">
            <div className="page-heading">
              <span className="eyebrow">DISCOVER YOUR NEXT MEAL</span>
              <h1>{menu ? menu.restaurant.name : 'Restaurants near you'}</h1>
              <p>
                {menu
                  ? menu.restaurant.description
                  : `Open restaurants in ${profile?.profile?.city || auth.city}, ranked by rating.`}
              </p>
              {menu && (
                <button className="text-button" onClick={() => setMenu(null)}>
                  ← Back to restaurants
                </button>
              )}
            </div>

            {menuNotice && <div className="inline-notice">{menuNotice}</div>}
            {conflictDish && (
              <div className="conflict-banner">
                <span>
                  Your cart contains items from another restaurant. Clear your cart and add{' '}
                  <b>{conflictDish.name}</b> instead?
                </span>
                <div className="conflict-actions">
                  <button className="primary" onClick={clearAndAddMenuDish}>
                    Clear cart & add
                  </button>
                  <button className="text-button" onClick={() => setConflictDish(null)}>
                    Keep current cart
                  </button>
                </div>
              </div>
            )}

            {menu ? (
              <>
                <div className="explore-toolbar">
                  <div className="menu-filter">
                    <button
                      className={menuFilter === 'all' ? 'selected' : ''}
                      onClick={() => setMenuFilter('all')}
                    >
                      All dishes
                    </button>
                    <button
                      className={menuFilter === 'veg' ? 'selected' : ''}
                      onClick={() => setMenuFilter('veg')}
                    >
                      Vegetarian
                    </button>
                    <button
                      className={menuFilter === 'jain' ? 'selected' : ''}
                      onClick={() => setMenuFilter('jain')}
                    >
                      Jain-friendly
                    </button>
                    <button
                      className={menuFilter === 'safe' ? 'selected' : ''}
                      onClick={() => setMenuFilter('safe')}
                    >
                      Safe for my profile
                    </button>
                  </div>
                  <input
                    className="search-input"
                    placeholder="Filter menu dishes…"
                    value={menuSearch}
                    onChange={(e) => setMenuSearch(e.target.value)}
                  />
                </div>
                <div className="dish-grid">
                  {filteredMenuDishes.map((d) => (
                    <article className="dish-card" key={d.id}>
                      <div className="dish-art">
                        <Utensils size={23} />
                        <span className={d.veg_type === 'veg' ? 'veg-mark' : 'nonveg-mark'}>
                          {d.veg_type === 'veg' ? 'VEG' : 'NON-VEG'}
                        </span>
                      </div>
                      <div className="dish-body">
                        <div className="restaurant-meta">
                          <span>★ {d.rating}</span>
                          <span>Spice {d.spice_level}/5</span>
                        </div>
                        <h3>{d.name}</h3>
                        <p>
                          ₹{d.price} · {d.prep_minutes} min prep
                        </p>
                        {d.allergens?.length > 0 && (
                          <small className="allergen-note">
                            Allergens: {d.allergens.join(', ')}
                          </small>
                        )}
                        {!d.safe_for_profile && (
                          <small className="unsafe-note">Not suitable for your current profile</small>
                        )}
                        <button
                          className="primary full"
                          disabled={!d.safe_for_profile}
                          onClick={() => addMenuDish(d)}
                        >
                          {d.safe_for_profile ? 'Add to cart' : 'Unavailable for your profile'}{' '}
                          <Plus size={15} />
                        </button>
                      </div>
                    </article>
                  ))}
                </div>
              </>
            ) : (
              <>
                <div className="explore-toolbar">
                  <div className="menu-filter">
                    {cuisines.map((c) => (
                      <button
                        key={c}
                        className={cuisineFilter === c ? 'selected' : ''}
                        onClick={() => setCuisineFilter(c)}
                      >
                        {c}
                      </button>
                    ))}
                  </div>
                  <input
                    className="search-input"
                    placeholder="Search restaurants or cuisine…"
                    value={restaurantSearch}
                    onChange={(e) => setRestaurantSearch(e.target.value)}
                  />
                </div>
                <div className="restaurant-grid">
                  {filteredRestaurants.map((r) => (
                    <article className="restaurant-card" key={r.id}>
                      <div className="restaurant-art">
                        <Utensils size={30} />
                        <span>{r.cuisine}</span>
                      </div>
                      <div className="restaurant-body">
                        <div className="restaurant-meta">
                          <span>★ {r.rating}</span>
                          <span>
                            <Clock3 size={13} /> {r.delivery_eta_minutes} min
                          </span>
                        </div>
                        <h3>{r.name}</h3>
                        <p>{r.description}</p>
                        <div className="restaurant-bottom">
                          <span>{r.is_open ? 'Open now' : 'Closed'}</span>
                          <button onClick={() => openMenu(r.id)}>
                            View menu <ArrowRight size={14} />
                          </button>
                        </div>
                      </div>
                    </article>
                  ))}
                </div>
              </>
            )}
          </section>
        )}

        {tab === 'profile' && profileDraft && (
          <section className="content-page">
            <div className="page-heading">
              <span className="eyebrow">PERSONALIZATION & SAFETY</span>
              <h1>Your food profile</h1>
              <p>Keep your dietary preferences and delivery details up to date.</p>
            </div>
            <form className="profile-edit-card" onSubmit={saveProfile}>
              <label>
                Diet preference
                <select
                  value={profileDraft.diet}
                  onChange={(e) => setProfileDraft({ ...profileDraft, diet: e.target.value })}
                >
                  <option value="veg">Vegetarian</option>
                  <option value="jain">Jain</option>
                  <option value="eggetarian">Eggetarian</option>
                  <option value="nonveg">Non-vegetarian</option>
                </select>
              </label>
              <label>
                Allergens <small>Click to toggle or type comma separated</small>
                <div className="allergen-chips">
                  {ALLERGEN_LIST.map((a) => {
                    const active = profileDraft.allergens
                      .split(',')
                      .map((x) => x.trim().toLowerCase())
                      .includes(a)
                    return (
                      <button
                        type="button"
                        key={a}
                        className={active ? 'chip active' : 'chip'}
                        onClick={() => toggleAllergenChip(a)}
                      >
                        {a}
                      </button>
                    )
                  })}
                </div>
                <input
                  value={profileDraft.allergens}
                  onChange={(e) => setProfileDraft({ ...profileDraft, allergens: e.target.value })}
                  placeholder="peanut, dairy"
                />
              </label>
              <div className="form-row">
                <label>
                  City
                  <select
                    value={profileDraft.city}
                    onChange={(e) => setProfileDraft({ ...profileDraft, city: e.target.value })}
                  >
                    {CITIES.map((c) => (
                      <option key={c}>{c}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Default budget (₹)
                  <input
                    type="number"
                    min="1"
                    value={profileDraft.budget}
                    onChange={(e) => setProfileDraft({ ...profileDraft, budget: e.target.value })}
                    required
                  />
                </label>
              </div>
              <label>
                Delivery address
                <input
                  value={profileDraft.address}
                  onChange={(e) => setProfileDraft({ ...profileDraft, address: e.target.value })}
                  placeholder="Add your delivery address"
                />
              </label>
              {profileSaved && <div className="profile-feedback">{profileSaved}</div>}
              <button className="primary" type="submit">
                Save profile <CheckCircle2 size={16} />
              </button>
              <p className="cart-hint">
                Changes are enforced by the backend during recommendations, cart additions and
                checkout.
              </p>
            </form>
          </section>
        )}

        {tab === 'orders' && (
          <section className="content-page">
            <div className="page-heading">
              <span className="eyebrow">YOUR ORDER HISTORY</span>
              <h1>Orders</h1>
              <p>Track your food from kitchen to doorstep, simulate stages, or cancel early.</p>
            </div>
            {orderNotice && <div className="inline-notice">{orderNotice}</div>}
            {orders.length === 0 ? (
              <div className="empty-state">
                <ShoppingBag size={30} />
                <h3>No orders yet</h3>
                <p>Your next favourite meal is just a chat away.</p>
                <button className="primary" onClick={() => setTab('chat')}>
                  Chat with Genie
                </button>
              </div>
            ) : (
              <div className="orders-list">
                {orders.map((o) => {
                  const isExpanded = trackedOrder?.order_id === o.order_id
                  const display = isExpanded ? trackedOrder : o
                  const canCancel = display.status === 'PLACED' || display.status === 'ACCEPTED'
                  const canAdvance = display.status !== 'DELIVERED' && display.status !== 'CANCELLED'
                  const stageIdx = ORDER_STAGES.indexOf(display.status)
                  return (
                    <article className="order-card-wrap" key={o.order_id}>
                      <div className="order-card">
                        <div>
                          <b>{o.order_id}</b>
                          <small>{o.items?.map((x) => `${x.name} × ${x.quantity}`).join(', ')}</small>
                        </div>
                        <div className={`order-status ${display.status === 'CANCELLED' ? 'cancelled' : ''}`}>
                          {display.status}
                        </div>
                        <strong>₹{o.total}</strong>
                        <button onClick={() => trackOrderDetail(o.order_id)}>
                          {isExpanded ? 'Refresh' : 'Track'}
                        </button>
                      </div>
                      {isExpanded && (
                        <div className="order-tracker">
                          <div className="tracker-meta">
                            <span>
                              <b>ETA:</b> {display.delivery_eta_minutes} min
                            </span>
                            <span>
                              <b>Address:</b> {display.delivery_address || 'Not provided'}
                            </span>
                          </div>
                          {display.status !== 'CANCELLED' ? (
                            <div className="stage-steps">
                              {ORDER_STAGES.map((st, idx) => (
                                <div
                                  key={st}
                                  className={`stage-step ${idx <= stageIdx ? 'done' : ''}`}
                                >
                                  <span />
                                  <small>{st.replaceAll('_', ' ')}</small>
                                </div>
                              ))}
                            </div>
                          ) : (
                            <div className="cancelled-note">
                              <XCircle size={15} /> This order was cancelled.
                            </div>
                          )}
                          <div className="tracker-actions">
                            {canAdvance && (
                              <button
                                className="primary"
                                onClick={() => simulateOrderStep(o.order_id)}
                              >
                                Simulate next stage
                              </button>
                            )}
                            {canCancel && (
                              <button
                                className="danger-btn"
                                onClick={() => cancelOrderAction(o.order_id)}
                              >
                                Cancel order
                              </button>
                            )}
                          </div>
                        </div>
                      )}
                    </article>
                  )
                })}
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  )
}

export default App
