import { createContext, useContext, useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Outlet, Route, Routes, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  ArrowRight,
  CalendarDays,
  Compass,
  Languages,
  LoaderCircle,
  Map,
  Menu,
  Sparkles,
  WalletCards,
  X,
} from 'lucide-react'
import { supabase } from './lib/supabase'
import { api } from './lib/api'

const destinations = [
  { name: 'Goa', country: 'India', type: 'Beaches', image: 'https://images.unsplash.com/photo-1512343879784-a960bf40e7f2?auto=format&fit=crop&w=900&q=80' },
  { name: 'Jaipur', country: 'India', type: 'Culture', image: 'https://images.unsplash.com/photo-1477587458883-47145ed94245?auto=format&fit=crop&w=900&q=80' },
  { name: 'Manali', country: 'India', type: 'Mountains', image: 'https://images.unsplash.com/photo-1626621341517-bbf3d9990a4a?auto=format&fit=crop&w=900&q=80' },
  { name: 'Udaipur', country: 'India', type: 'Heritage', image: 'https://images.unsplash.com/photo-1599661046289-e31897846e41?auto=format&fit=crop&w=900&q=80' },
  { name: 'Kerala', country: 'India', type: 'Backwaters', image: 'https://images.unsplash.com/photo-1602216056096-3b40cc0c9944?auto=format&fit=crop&w=900&q=80' },
  { name: 'Leh Ladakh', country: 'India', type: 'Mountains', image: 'https://images.unsplash.com/photo-1581793745862-99fde7fa73d2?auto=format&fit=crop&w=900&q=80' },
  { name: 'Varanasi', country: 'India', type: 'Spiritual', image: 'https://images.unsplash.com/photo-1561361513-2d000a50f0dc?auto=format&fit=crop&w=900&q=80' },
  { name: 'Rishikesh', country: 'India', type: 'Adventure', image: 'https://images.unsplash.com/photo-1589802829985-817e51171b92?auto=format&fit=crop&w=900&q=80' },
  { name: 'Andaman Islands', country: 'India', type: 'Beaches', image: 'https://images.unsplash.com/photo-1589308078059-be1415eab4c3?auto=format&fit=crop&w=900&q=80' },
  { name: 'Darjeeling', country: 'India', type: 'Hills', image: 'https://images.unsplash.com/photo-1544735716-392fe2489ffa?auto=format&fit=crop&w=900&q=80' },
  { name: 'Tokyo', country: 'Japan', type: 'City', image: 'https://images.unsplash.com/photo-1540959733332-eab4deabeeaf?auto=format&fit=crop&w=900&q=80' },
  { name: 'Kyoto', country: 'Japan', type: 'Culture', image: 'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=900&q=80' },
  { name: 'Paris', country: 'France', type: 'Romance', image: 'https://images.unsplash.com/photo-1502602898657-3e91760cbb34?auto=format&fit=crop&w=900&q=80' },
  { name: 'Bali', country: 'Indonesia', type: 'Beaches', image: 'https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=900&q=80' },
  { name: 'Dubai', country: 'UAE', type: 'Luxury', image: 'https://images.unsplash.com/photo-1512453979798-5ea266f8880c?auto=format&fit=crop&w=900&q=80' },
  { name: 'Singapore', country: 'Singapore', type: 'City', image: 'https://images.unsplash.com/photo-1525625293386-3f8f99389edd?auto=format&fit=crop&w=900&q=80' },
  { name: 'Bangkok', country: 'Thailand', type: 'Street Food', image: 'https://images.unsplash.com/photo-1508009603885-50cf7c579365?auto=format&fit=crop&w=900&q=80' },
  { name: 'Rome', country: 'Italy', type: 'History', image: 'https://images.unsplash.com/photo-1552832230-c0197dd311b5?auto=format&fit=crop&w=900&q=80' },
  { name: 'Swiss Alps', country: 'Switzerland', type: 'Mountains', image: 'https://images.unsplash.com/photo-1531366936337-7c912a4589a7?auto=format&fit=crop&w=900&q=80' },
  { name: 'Santorini', country: 'Greece', type: 'Islands', image: 'https://images.unsplash.com/photo-1613395877344-13d4a8e0d49e?auto=format&fit=crop&w=900&q=80' },
  { name: 'New York', country: 'USA', type: 'City', image: 'https://images.unsplash.com/photo-1496442226666-8d4d0e62e6e9?auto=format&fit=crop&w=900&q=80' },
  { name: 'London', country: 'UK', type: 'Culture', image: 'https://images.unsplash.com/photo-1513635269975-59663e0ac1ad?auto=format&fit=crop&w=900&q=80' },
  { name: 'Maldives', country: 'Maldives', type: 'Beaches', image: 'https://images.unsplash.com/photo-1514282401047-d79a71a590e8?auto=format&fit=crop&w=900&q=80' },
  { name: 'Istanbul', country: 'Turkey', type: 'Heritage', image: 'https://images.unsplash.com/photo-1524231757912-21f4fe3a7200?auto=format&fit=crop&w=900&q=80' },
]

const LanguageContext = createContext({ language: 'en', setLanguage: () => {} })
const languageNames = { en: 'EN', hi: 'HI', mr: 'MR' }
const todayDate = new Date().toISOString().slice(0, 10)

function getErrorMessage(error, fallback) {
  return error.response?.data?.detail || error.message || fallback
}

function getAuthErrorMessage(error, register) {
  const code = error?.code
  const message = error?.message?.toLowerCase()

  if (!register && (code === 'invalid_credentials' || message === 'invalid login credentials')) {
    return 'Email or password is incorrect. Check your details, or create an account if you are new to Wayfinder.'
  }
  if (!register && (code === 'email_not_confirmed' || message === 'email not confirmed')) {
    return 'Please confirm your email before logging in. For demo accounts, email confirmation must be disabled in Supabase Auth settings.'
  }

  return getErrorMessage(error, 'Authentication failed. Please try again.')
}

function formatDate(value) {
  if (!value) return 'Date not set'
  return new Date(`${value}T00:00:00`).toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

function Feedback({ children, success = false }) {
  if (!children) return null
  return <div className={success ? 'success-message' : 'error-message'} role={success ? 'status' : 'alert'}>{children}</div>
}

function Nav({ compact = false }) {
  const [open, setOpen] = useState(false)
  const { language, setLanguage } = useContext(LanguageContext)
  return (
    <nav className={`nav ${compact ? 'nav-compact' : ''}`}>
      <Link className="brand" to="/">
        <span className="brand-mark"><Compass size={20} /></span>
        <span>Wayfinder</span>
      </Link>
      <button className="icon-button nav-toggle" onClick={() => setOpen(!open)} aria-label="Toggle navigation">
        {open ? <X /> : <Menu />}
      </button>
      <div className={`nav-links ${open ? 'nav-open' : ''}`}>
        <Link to="/explore">Explore</Link>
        <Link to="/dashboard">My trips</Link>
        <label className="language-button">
          <Languages size={17} />
          <select aria-label="Itinerary language" value={language} onChange={(event) => setLanguage(event.target.value)}>
            <option value="en">EN</option>
            <option value="hi">HI</option>
            <option value="mr">MR</option>
          </select>
        </label>
        <Link className="button button-ghost" to="/login">Log in</Link>
        <Link className="button button-primary" to="/plan">Plan a trip</Link>
      </div>
    </nav>
  )
}

function Landing() {
  const navigate = useNavigate()
  const [destination, setDestination] = useState('')
  const search = () => navigate(destination ? `/plan?destination=${encodeURIComponent(destination)}` : '/explore')

  return (
    <main>
      <Nav />
      <section className="hero-section">
        <div className="hero-overlay" />
        <div className="hero-content">
          <span className="eyebrow"><Sparkles size={15} /> AI-powered trip planning</span>
          <h1>Your Journey,<br /><em>Intelligently Planned.</em></h1>
          <p>Tell us how you love to travel. Get a thoughtful, day-by-day itinerary shaped around you.</p>
          <div className="search-panel">
            <div className="search-field">
              <Map size={20} />
              <input value={destination} onChange={(e) => setDestination(e.target.value)} placeholder="Where do you want to go?" />
            </div>
            <button className="button button-primary search-button" onClick={search}>Explore <ArrowRight size={18} /></button>
          </div>
        </div>
      </section>

      <section className="section destinations-section">
        <div className="section-heading">
          <div><span className="kicker">Popular now</span><h2>Places worth the journey</h2></div>
          <Link className="text-link" to="/explore">View all destinations <ArrowRight size={16} /></Link>
        </div>
        <div className="destination-grid">
          {destinations.map((item) => (
            <Link className="destination-card" to={`/plan?destination=${item.name}`} key={item.name}>
              <img src={item.image} alt={item.name} />
              <div className="destination-shade" />
              <div className="destination-info">
                <span>{item.type}</span>
                <h3>{item.name}</h3>
                <p>{item.country}</p>
              </div>
            </Link>
          ))}
        </div>
      </section>

      <section className="section how-section">
        <span className="kicker">Simple from the start</span>
        <h2>From idea to itinerary in minutes</h2>
        <div className="steps-grid">
          <article><span>01</span><Compass /><h3>Share your style</h3><p>Tell us your budget, pace, interests and travel companions.</p></article>
          <article><span>02</span><Sparkles /><h3>Let AI shape it</h3><p>Receive a personalized route with costs and estimated travel times.</p></article>
          <article><span>03</span><CalendarDays /><h3>Make it yours</h3><p>Edit activities, track expenses and take the plan wherever you go.</p></article>
        </div>
      </section>
    </main>
  )
}

function AuthPage({ register = false }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(false)
  const [checkingSession, setCheckingSession] = useState(Boolean(supabase))
  const location = useLocation()
  const navigate = useNavigate()
  const requestedPath = location.state?.from?.pathname
  const isAuthPath = requestedPath === '/login' || requestedPath === '/register'
  const redirectPath = typeof requestedPath === 'string'
    && requestedPath.startsWith('/')
    && !requestedPath.startsWith('//')
    && !isAuthPath
    ? requestedPath
    : '/dashboard'

  useEffect(() => {
    if (!supabase) return undefined

    let active = true
    const redirectIfAuthenticated = (session) => {
      if (!active) return
      if (session) navigate(redirectPath, { replace: true })
      else setCheckingSession(false)
    }
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      redirectIfAuthenticated(session)
    })

    supabase.auth.getSession().then(({ data, error: sessionError }) => {
      if (!active) return
      if (sessionError) {
        setError(getErrorMessage(sessionError, 'Could not restore your session.'))
        setCheckingSession(false)
        return
      }
      redirectIfAuthenticated(data.session)
    }).catch((sessionError) => {
      if (!active) return
      setError(getErrorMessage(sessionError, 'Could not restore your session.'))
      setCheckingSession(false)
    })

    return () => {
      active = false
      subscription.unsubscribe()
    }
  }, [navigate, redirectPath])

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setNotice('')
    setLoading(true)
    try {
      if (!supabase) throw new Error('Supabase is not configured. Add the VITE_SUPABASE environment variables.')
      if (register) {
        const { data, error: authError } = await supabase.auth.signUp({
          email: email.trim(),
          password,
        })
        if (authError) throw authError
        if (data.session) navigate(redirectPath, { replace: true })
        else setNotice('Account created, but automatic sign-in did not complete. Try logging in with the email and password you just used.')
      } else {
        const { data, error: authError } = await supabase.auth.signInWithPassword({ email: email.trim(), password })
        if (authError) throw authError
        if (!data.session) throw new Error('Supabase did not return an active session.')
        navigate(redirectPath, { replace: true })
      }
    } catch (err) {
      setError(getAuthErrorMessage(err, register))
    } finally {
      setLoading(false)
    }
  }

  if (checkingSession) {
    return <main className="auth-page"><div className="page-loading"><LoaderCircle className="spin" /> Checking your session…</div></main>
  }

  return (
    <main className="auth-page">
      <Nav compact />
      <section className="auth-card">
        <span className="kicker">{register ? 'CREATE ACCOUNT' : 'MEMBER SIGN IN'}</span>
        <h1>{register ? 'Create your account' : 'Log in to Wayfinder'}</h1>
        <p className="auth-description">
          {register
            ? 'New to Wayfinder? Register with your email and choose a password.'
            : 'Already registered? Enter your email and password to continue.'}
        </p>
        <form onSubmit={submit}>
          <label>Email address<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" placeholder="demo-user@example.com" /></label>
          <label>{register ? 'Choose a password' : 'Password'}<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} autoComplete={register ? 'new-password' : 'current-password'} /></label>
          <Feedback success>{notice}</Feedback>
          {error && <div className="error-message">{error}</div>}
          <button className="button button-primary form-submit" disabled={loading}>
            {loading ? <LoaderCircle className="spin" size={18} /> : register ? 'Create account' : 'Log in'}
          </button>
        </form>
        <p className="auth-switch">{register ? 'Already have an account?' : 'New to Wayfinder?'} <Link to={register ? '/login' : '/register'} state={location.state}>{register ? 'Log in' : 'Create account'}</Link></p>
      </section>
    </main>
  )
}

function Protected({ children }) {
  const location = useLocation()
  const [session, setSession] = useState(() => (supabase ? undefined : null))
  const [error, setError] = useState('')
  useEffect(() => {
    if (!supabase) return undefined
    let active = true
    let authStateReceived = false
    const { data: subscription } = supabase.auth.onAuthStateChange((_event, next) => {
      if (!active) return
      authStateReceived = true
      setSession(next)
    })
    supabase.auth.getSession().then(({ data, error: sessionError }) => {
      if (!active || authStateReceived) return
      if (sessionError) {
        setError(sessionError.message)
        setSession(null)
        return
      }
      setSession(data.session)
    }).catch((sessionError) => {
      if (!active || authStateReceived) return
      setError(getErrorMessage(sessionError, 'Could not restore your session.'))
      setSession(null)
    })
    return () => {
      active = false
      subscription.subscription.unsubscribe()
    }
  }, [])
  if (session === undefined) return <div className="page-loading"><LoaderCircle className="spin" /> Loading</div>
  if (error) return <main className="auth-page"><section className="auth-card"><Feedback>{error}</Feedback><Link className="button button-primary form-submit" to="/login">Go to login</Link></section></main>
  return session
    ? (typeof children === 'function' ? children(session) : children)
    : <Navigate to="/login" state={{ from: location }} replace />
}

function AppShell({ session }) {
  const navigate = useNavigate()
  const [signingOut, setSigningOut] = useState(false)
  const [error, setError] = useState('')

  const signOut = async () => {
    if (!supabase) return
    setSigningOut(true)
    setError('')
    try {
      const { error: authError } = await supabase.auth.signOut()
      if (authError) throw authError
      navigate('/', { replace: true })
    } catch (signOutError) {
      setError(getErrorMessage(signOutError, 'Could not sign out.'))
    } finally {
      setSigningOut(false)
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" to="/"><span className="brand-mark"><Compass size={20} /></span><span>Wayfinder</span></Link>
        <nav className="sidebar-links" aria-label="Main navigation">
          <Link to="/dashboard">Overview</Link>
          <Link to="/plan">Plan a trip</Link>
          <Link to="/explore">Explore</Link>
          <Link to="/budget">Budget</Link>
        </nav>
        <div className="sidebar-account">
          <span>{session?.user?.email || 'Signed in'}</span>
          <button className="button button-ghost" onClick={signOut} disabled={signingOut}>
            {signingOut ? 'Signing out…' : 'Sign out'}
          </button>
        </div>
      </aside>
      <main className="dashboard-main">
        <nav className="mobile-app-nav" aria-label="Mobile navigation">
          <Link to="/dashboard">Trips</Link>
          <Link to="/plan">Plan</Link>
          <Link to="/explore">Explore</Link>
          <Link to="/budget">Budget</Link>
          <button onClick={signOut} disabled={signingOut}>{signingOut ? 'Signing out…' : 'Sign out'}</button>
        </nav>
        <Feedback>{error}</Feedback>
        <Outlet />
      </main>
    </div>
  )
}

function ProtectedShell() {
  return <Protected>{(session) => <AppShell session={session} />}</Protected>
}

function downloadTripPdf(tripId, title) {
  return api.get(`/api/trips/${tripId}/export/pdf`, { responseType: 'blob' }).then(({ data }) => {
    const url = URL.createObjectURL(data)
    const link = document.createElement('a')
    link.href = url
    link.download = `${title || 'trip'}.pdf`.replace(/[\\/:*?"<>|]/g, '-')
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  })
}

function Dashboard() {
  const [trips, setTrips] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busyId, setBusyId] = useState('')

  useEffect(() => {
    let active = true
    api.get('/api/trips').then(({ data }) => {
      if (active) setTrips(data)
    }).catch((loadError) => {
      if (active) setError(getErrorMessage(loadError, 'Could not load your trips.'))
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [])

  const planned = trips.filter((trip) => trip.status === 'planned').length
  const upcoming = trips.filter((trip) => (
    trip.departure_date >= todayDate && trip.status !== 'completed' && trip.status !== 'cancelled'
  )).length
  const completed = trips.filter((trip) => trip.status === 'completed' || trip.return_date < todayDate).length

  const exportTrip = async (trip) => {
    setBusyId(trip.id)
    setError('')
    try {
      await downloadTripPdf(trip.id, trip.title)
      setNotice('PDF export downloaded.')
    } catch (exportError) {
      setError(getErrorMessage(exportError, 'Could not export this trip.'))
    } finally {
      setBusyId('')
    }
  }

  const completeTrip = async (trip) => {
    setBusyId(trip.id)
    setError('')
    try {
      const { data } = await api.put(`/api/trips/${trip.id}`, { status: 'completed' })
      setTrips((current) => current.map((item) => item.id === trip.id ? { ...item, ...data } : item))
      setNotice('Trip marked as completed.')
    } catch (updateError) {
      setError(getErrorMessage(updateError, 'Could not update this trip.'))
    } finally {
      setBusyId('')
    }
  }

  const deleteTrip = async (trip) => {
    if (!window.confirm(`Delete "${trip.title}" and its saved itinerary?`)) return
    setBusyId(trip.id)
    setError('')
    try {
      await api.delete(`/api/trips/${trip.id}`)
      setTrips((current) => current.filter((item) => item.id !== trip.id))
      setNotice('Trip deleted.')
    } catch (deleteError) {
      setError(getErrorMessage(deleteError, 'Could not delete this trip.'))
    } finally {
      setBusyId('')
    }
  }

  return (
    <section>
      <div className="dashboard-header">
        <div><span className="kicker">My travel space</span><h1>Good to see you</h1></div>
        <Link className="button button-primary" to="/plan"><Sparkles size={17} /> Plan new trip</Link>
      </div>
      <Feedback>{error}</Feedback>
      <Feedback success>{notice}</Feedback>
      <div className="stat-grid">
        <article><span>Planned trips</span><strong>{loading ? '…' : planned}</strong></article>
        <article><span>Upcoming</span><strong>{loading ? '…' : upcoming}</strong></article>
        <article><span>Completed</span><strong>{loading ? '…' : completed}</strong></article>
      </div>
      {loading && <div className="page-loading"><LoaderCircle className="spin" /> Loading your trips</div>}
      {!loading && !error && trips.length === 0 && (
        <div className="empty-state"><Compass size={34} /><h2>Your next adventure starts here</h2><p>Plan a trip to see it here.</p><Link className="button button-primary" to="/plan">Create a trip</Link></div>
      )}
      {!loading && trips.length > 0 && (
        <div className="trip-list">
          {trips.map((trip) => (
            <article className="trip-card" key={trip.id}>
              <div>
                <span className="kicker">{trip.status || 'planned'}</span>
                <h2>{trip.title}</h2>
                <p>{trip.destination} · {formatDate(trip.departure_date)} – {formatDate(trip.return_date)}</p>
                <p>{trip.currency || 'INR'} {Number(trip.total_budget || 0).toLocaleString()}</p>
              </div>
              <div className="trip-actions">
                <Link className="button button-secondary" to={`/dashboard/trips/${trip.id}`}>View trip</Link>
                <button className="button button-secondary" onClick={() => exportTrip(trip)} disabled={busyId === trip.id}>Export PDF</button>
                {trip.status !== 'completed' && <button className="button button-secondary" onClick={() => completeTrip(trip)} disabled={busyId === trip.id}>Mark complete</button>}
                <button className="button button-danger" onClick={() => deleteTrip(trip)} disabled={busyId === trip.id}>Delete</button>
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}

function ActivityList({ activities, currency }) {
  return activities.map((activity, index) => (
    <div className="activity-row" key={`${activity.name}-${index}`}>
      <span className="activity-dot" />
      <div><strong>{activity.name}</strong><p>{activity.location} · {activity.recommended_time} · {activity.duration_minutes} min</p></div>
      <span>{currency} {Number(activity.estimated_cost || 0).toLocaleString()}</span>
    </div>
  ))
}

function WeatherCard({ weather, loading, error, onRefresh }) {
  return (
    <section className="weather-card">
      <div className="weather-heading"><div><span className="kicker">Current conditions</span><h3>{weather ? `${weather.city}, ${weather.country}` : 'Weather'}</h3></div>
        <button className="button button-secondary" onClick={onRefresh} disabled={loading}>{loading ? 'Checking…' : 'Check weather'}</button>
      </div>
      {loading && <div className="page-loading"><LoaderCircle className="spin" /> Loading current weather</div>}
      <Feedback>{error}</Feedback>
      {weather && <p>{weather.description} · {Math.round(weather.temperature_c)}°C (feels like {Math.round(weather.feels_like_c)}°C) · Humidity {weather.humidity_percent}% · Wind {weather.wind_speed_mps} m/s</p>}
      {!weather && !error && !loading && <p>Weather is fetched from OpenWeather when requested.</p>}
    </section>
  )
}

function PlanTrip() {
  const [searchParams] = useSearchParams()
  const { language } = useContext(LanguageContext)
  const [form, setForm] = useState(() => ({
    starting_location: '',
    destination: searchParams.get('destination') || '',
    departure_date: '',
    return_date: '',
    travelers: 2,
    adults: 2,
    children: 0,
    total_budget: 50000,
    currency: 'INR',
    interests: ['Culture', 'Food'],
    travel_style: 'Friends',
    transportation_preference: 'Public transport',
    accommodation_preference: 'Mid-range',
    food_preference: 'Local cuisine',
    activity_intensity: 'Moderate',
  }))
  const [itinerary, setItinerary] = useState(null)
  const [savedTrip, setSavedTrip] = useState(null)
  const [weather, setWeather] = useState(null)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [weatherLoading, setWeatherLoading] = useState(false)
  const [error, setError] = useState('')
  const [weatherError, setWeatherError] = useState('')
  const [notice, setNotice] = useState('')

  const update = (name, value) => setForm((current) => ({ ...current, [name]: value }))

  const generate = async (event) => {
    event.preventDefault()
    setLoading(true)
    setError('')
    setNotice('')
    setSavedTrip(null)
    setItinerary(null)
    setWeather(null)
    setWeatherError('')
    try {
      const { data } = await api.post('/api/ai/generate-itinerary', { ...form, language })
      setItinerary(data)
    } catch (generateError) {
      setError(getErrorMessage(generateError, 'Unable to generate itinerary.'))
    } finally {
      setLoading(false)
    }
  }

  const saveTrip = async () => {
    if (!itinerary) return
    setSaving(true)
    setError('')
    setNotice('')
    try {
      const { data } = await api.post('/api/trips', {
        title: itinerary.title,
        destination: itinerary.destination,
        starting_location: form.starting_location,
        departure_date: form.departure_date,
        return_date: form.return_date,
        total_budget: Number(form.total_budget),
        currency: form.currency,
        itinerary,
      })
      setSavedTrip(data)
      setNotice('Itinerary saved to your trips.')
    } catch (saveError) {
      setError(getErrorMessage(saveError, 'Could not save this trip.'))
    } finally {
      setSaving(false)
    }
  }

  const loadWeather = async () => {
    if (!form.destination.trim()) {
      setWeatherError('Enter a destination before checking weather.')
      return
    }
    setWeatherLoading(true)
    setWeatherError('')
    try {
      const { data } = await api.get('/api/weather', { params: { city: form.destination } })
      setWeather(data)
    } catch (weatherRequestError) {
      setWeatherError(getErrorMessage(weatherRequestError, 'Could not load weather.'))
    } finally {
      setWeatherLoading(false)
    }
  }

  return (
    <section className="plan-page">
      <div className="dashboard-header"><div><span className="kicker">Build your route</span><h1>Plan a new trip</h1></div></div>
      <div className="plan-layout">
        <form className="preference-form" onSubmit={generate}>
          <h2>Travel details</h2>
          <div className="form-grid">
            <label>Starting location<input required minLength="2" value={form.starting_location} onChange={(event) => update('starting_location', event.target.value)} /></label>
            <label>Destination<input required minLength="2" value={form.destination} onChange={(event) => update('destination', event.target.value)} /></label>
            <label>Departure<input type="date" required value={form.departure_date} onChange={(event) => update('departure_date', event.target.value)} /></label>
            <label>Return<input type="date" required min={form.departure_date || undefined} value={form.return_date} onChange={(event) => update('return_date', event.target.value)} /></label>
            <label>Travelers<input type="number" min="1" max="50" value={form.travelers} onChange={(event) => update('travelers', Number(event.target.value))} /></label>
            <label>Total budget ({form.currency})<input type="number" min="1" value={form.total_budget} onChange={(event) => update('total_budget', Number(event.target.value))} /></label>
            <label>Adults<input type="number" min="1" max="50" value={form.adults} onChange={(event) => update('adults', Number(event.target.value))} /></label>
            <label>Children<input type="number" min="0" max="50" value={form.children} onChange={(event) => update('children', Number(event.target.value))} /></label>
            <label>Travel style<select value={form.travel_style} onChange={(event) => update('travel_style', event.target.value)}><option>Friends</option><option>Family</option><option>Solo</option><option>Couple</option></select></label>
            <label>Transport<select value={form.transportation_preference} onChange={(event) => update('transportation_preference', event.target.value)}><option>Public transport</option><option>Car</option><option>Walking</option><option>Mixed</option></select></label>
            <label>Accommodation<select value={form.accommodation_preference} onChange={(event) => update('accommodation_preference', event.target.value)}><option>Budget</option><option>Mid-range</option><option>Luxury</option></select></label>
            <label>Food preference<select value={form.food_preference} onChange={(event) => update('food_preference', event.target.value)}><option>Local cuisine</option><option>Vegetarian</option><option>Vegan</option><option>Any</option></select></label>
          </div>
          <label>Travel interests
            <select multiple value={form.interests} onChange={(event) => update('interests', [...event.target.selectedOptions].map((option) => option.value))}>
              {['Culture', 'Food', 'Nature', 'Adventure', 'Shopping', 'Photography', 'Beaches', 'Wildlife'].map((value) => <option key={value}>{value}</option>)}
            </select>
          </label>
          <Feedback>{error}</Feedback>
          <button className="button button-primary form-submit" disabled={loading}>{loading ? <><LoaderCircle className="spin" /> Generating…</> : <><Sparkles size={17} /> Generate itinerary</>}</button>
        </form>

        <div className="itinerary-preview">
          {!itinerary && !loading && <div className="empty-state"><Map size={34} /><h2>Your itinerary preview</h2><p>Complete the preferences to generate a day-by-day plan.</p></div>}
          {loading && <div className="page-loading"><LoaderCircle className="spin" /> Requesting a personalized itinerary from Groq</div>}
          {itinerary && (
            <div>
              <div className="itinerary-heading"><span className="source-pill">Groq AI</span><h2>{itinerary.title}</h2><p>{itinerary.summary}</p></div>
              {itinerary.days.map((day) => (
                <article className="day-card" key={day.day_number}>
                  <h3>Day {day.day_number} <span>{formatDate(day.date)}</span></h3>
                  {['morning', 'afternoon', 'evening', 'restaurants'].map((period) => (
                    <div key={period}><h4>{period[0].toUpperCase() + period.slice(1)}</h4><ActivityList activities={day[period] || []} currency={form.currency} /></div>
                  ))}
                  <p className="day-total">Estimated daily total: {form.currency} {Number(day.estimated_transportation_cost + day.estimated_food_cost + day.estimated_activity_cost).toLocaleString()}</p>
                </article>
              ))}
              <p className="disclaimer">{itinerary.disclaimer}</p>
              <div className="workflow-actions">
                <button className="button button-primary" onClick={saveTrip} disabled={saving || Boolean(savedTrip)}>{saving ? 'Saving…' : savedTrip ? 'Saved' : 'Save trip'}</button>
                {savedTrip && <Link className="button button-secondary" to={`/dashboard/trips/${savedTrip.id}`}>View saved trip</Link>}
              </div>
              <Feedback success>{notice}</Feedback>
              <WeatherCard weather={weather} loading={weatherLoading} error={weatherError} onRefresh={loadWeather} />
            </div>
          )}
        </div>
      </div>
    </section>
  )
}

function TripDetail() {
  const { tripId } = useParams()
  const [trip, setTrip] = useState(null)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [weather, setWeather] = useState(null)
  const [weatherLoading, setWeatherLoading] = useState(false)
  const [error, setError] = useState('')
  const [weatherError, setWeatherError] = useState('')
  const [notice, setNotice] = useState('')

  useEffect(() => {
    let active = true
    api.get(`/api/trips/${tripId}`).then(({ data }) => {
      if (active) setTrip(data)
    }).catch((loadError) => {
      if (active) setError(getErrorMessage(loadError, 'Could not load this trip.'))
    }).finally(() => {
      if (active) setLoading(false)
    })
    return () => { active = false }
  }, [tripId])

  const loadWeather = async () => {
    if (!trip?.destination) return
    setWeatherLoading(true)
    setWeatherError('')
    try {
      const { data } = await api.get('/api/weather', { params: { city: trip.destination } })
      setWeather(data)
    } catch (weatherRequestError) {
      setWeatherError(getErrorMessage(weatherRequestError, 'Could not load weather.'))
    } finally {
      setWeatherLoading(false)
    }
  }

  const exportPdf = async () => {
    setExporting(true)
    setError('')
    setNotice('')
    try {
      await downloadTripPdf(trip.id, trip.title)
      setNotice('PDF export downloaded.')
    } catch (exportError) {
      setError(getErrorMessage(exportError, 'Could not export this trip.'))
    } finally {
      setExporting(false)
    }
  }

  if (loading) return <div className="page-loading"><LoaderCircle className="spin" /> Loading trip</div>
  if (error && !trip) return <section><Feedback>{error}</Feedback><Link to="/dashboard">Back to trips</Link></section>
  if (!trip) return null

  return (
    <section>
      <div className="dashboard-header">
        <div><span className="kicker">{trip.status || 'planned'}</span><h1>{trip.title}</h1><p>{trip.destination} · {formatDate(trip.departure_date)} – {formatDate(trip.return_date)}</p></div>
        <div className="trip-actions"><button className="button button-secondary" onClick={exportPdf} disabled={exporting}>{exporting ? 'Exporting…' : 'Export PDF'}</button><Link className="button button-secondary" to="/dashboard">Back to trips</Link></div>
      </div>
      <Feedback>{error}</Feedback>
      <Feedback success>{notice}</Feedback>
      <p>Budget: {trip.currency || 'INR'} {Number(trip.total_budget || 0).toLocaleString()}</p>
      {trip.itinerary ? (
        <>
          <p>{trip.itinerary.summary}</p>
          {(trip.itinerary.days || []).map((day) => (
            <article className="day-card" key={day.day_number}>
              <h3>Day {day.day_number} <span>{formatDate(day.date)}</span></h3>
              {['morning', 'afternoon', 'evening', 'restaurants'].map((period) => (
                <div key={period}><h4>{period[0].toUpperCase() + period.slice(1)}</h4><ActivityList activities={day[period] || []} currency={trip.currency || 'INR'} /></div>
              ))}
            </article>
          ))}
          <p className="disclaimer">{trip.itinerary.disclaimer}</p>
        </>
      ) : <div className="empty-state"><h2>No itinerary saved</h2><Link className="button button-primary" to="/plan">Generate one</Link></div>}
      <WeatherCard weather={weather} loading={weatherLoading} error={weatherError} onRefresh={loadWeather} />
    </section>
  )
}

function Explore() {
  return (
    <section>
      <div className="dashboard-header"><div><span className="kicker">Destination explorer</span><h1>Find your next place</h1></div></div>
      <div className="destination-grid">
        {destinations.map((item) => (
          <Link className="destination-card" to={`/plan?destination=${encodeURIComponent(item.name)}`} key={item.name}>
            <img src={item.image} alt={item.name} /><div className="destination-shade" />
            <div className="destination-info"><span>{item.type}</span><h3>{item.name}</h3><p>{item.country}</p></div>
          </Link>
        ))}
      </div>
    </section>
  )
}

function PublicExplore() {
  return (
    <main>
      <Nav />
      <Explore />
    </main>
  )
}

function Budget() {
  const [trips, setTrips] = useState([])
  const [tripsLoading, setTripsLoading] = useState(true)
  const [tripError, setTripError] = useState('')
  const [selectedTripId, setSelectedTripId] = useState('')
  const [expenses, setExpenses] = useState([])
  const [expensesLoading, setExpensesLoading] = useState(true)
  const [expensesError, setExpensesError] = useState('')
  const [notice, setNotice] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [budgetDrafts, setBudgetDrafts] = useState({})
  const [expenseForm, setExpenseForm] = useState({
    category: 'Transport',
    description: '',
    amount: '',
    expense_date: todayDate,
  })

  useEffect(() => {
    let active = true
    api.get('/api/trips').then(({ data }) => {
      if (active) setTrips(data)
    }).catch((loadError) => {
      if (active) setTripError(getErrorMessage(loadError, 'Could not load your trips.'))
    }).finally(() => {
      if (active) setTripsLoading(false)
    })
    return () => { active = false }
  }, [])

  const selectedTripIdEffective = selectedTripId || trips[0]?.id || ''
  const selectedTrip = trips.find((trip) => trip.id === selectedTripIdEffective)

  useEffect(() => {
    if (!selectedTripIdEffective) return undefined
    let active = true
    api.get(`/api/trips/${selectedTripIdEffective}/expenses`).then(({ data }) => {
      if (active) setExpenses(data)
    }).catch((loadError) => {
      if (active) setExpensesError(getErrorMessage(loadError, 'Could not load expenses.'))
    }).finally(() => {
      if (active) setExpensesLoading(false)
    })
    return () => { active = false }
  }, [selectedTripIdEffective])

  const spent = expenses.reduce((total, expense) => total + Number(expense.amount || 0), 0)
  const budgetDraft = budgetDrafts[selectedTripIdEffective] ?? selectedTrip?.total_budget ?? ''

  const saveBudget = async (event) => {
    event.preventDefault()
    if (!selectedTrip) return
    setSubmitting(true)
    setTripError('')
    setNotice('')
    try {
      const { data } = await api.put(`/api/trips/${selectedTrip.id}`, { total_budget: Number(budgetDraft) })
      setTrips((current) => current.map((trip) => trip.id === selectedTrip.id ? { ...trip, ...data } : trip))
      setNotice('Trip budget updated.')
    } catch (saveError) {
      setTripError(getErrorMessage(saveError, 'Could not update the budget.'))
    } finally {
      setSubmitting(false)
    }
  }

  const addExpense = async (event) => {
    event.preventDefault()
    if (!selectedTrip) return
    setSubmitting(true)
    setExpensesError('')
    setNotice('')
    try {
      const { data } = await api.post(`/api/trips/${selectedTrip.id}/expenses`, {
        ...expenseForm,
        amount: Number(expenseForm.amount),
      })
      setExpenses((current) => [data, ...current])
      setExpenseForm((current) => ({ ...current, description: '', amount: '' }))
      setNotice('Expense added.')
    } catch (addError) {
      setExpensesError(getErrorMessage(addError, 'Could not add this expense.'))
    } finally {
      setSubmitting(false)
    }
  }

  const deleteExpense = async (expense) => {
    if (!selectedTrip || !window.confirm('Delete this expense?')) return
    setSubmitting(true)
    setExpensesError('')
    try {
      await api.delete(`/api/trips/${selectedTrip.id}/expenses/${expense.id}`)
      setExpenses((current) => current.filter((item) => item.id !== expense.id))
      setNotice('Expense deleted.')
    } catch (deleteError) {
      setExpensesError(getErrorMessage(deleteError, 'Could not delete this expense.'))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section>
      <div className="dashboard-header"><div><span className="kicker">Travel budget</span><h1>Expense overview</h1></div></div>
      <Feedback>{tripError || expensesError}</Feedback>
      <Feedback success>{notice}</Feedback>
      {tripsLoading ? <div className="page-loading"><LoaderCircle className="spin" /> Loading trips</div> : null}
      {!tripsLoading && trips.length === 0 && <div className="empty-state"><WalletCards size={34} /><h2>No trips to budget</h2><p>Create a trip before adding expenses.</p><Link className="button button-primary" to="/plan">Plan a trip</Link></div>}
      {selectedTrip && (
        <>
          <label className="trip-picker">Trip
            <select value={selectedTripIdEffective} onChange={(event) => { setExpenses([]); setExpensesLoading(true); setExpensesError(''); setSelectedTripId(event.target.value) }}>
              {trips.map((trip) => <option value={trip.id} key={trip.id}>{trip.title} — {trip.destination}</option>)}
            </select>
          </label>
          <div className="stat-grid budget-stats">
            <article><span>Planned budget</span><strong>{selectedTrip.currency} {Number(selectedTrip.total_budget || 0).toLocaleString()}</strong></article>
            <article><span>Recorded expenses</span><strong>{selectedTrip.currency} {spent.toLocaleString()}</strong></article>
            <article><span>Remaining</span><strong>{selectedTrip.currency} {(Number(selectedTrip.total_budget || 0) - spent).toLocaleString()}</strong></article>
          </div>
          <div className="budget-layout">
            <form className="preference-form" onSubmit={saveBudget}>
              <h2>Plan your budget</h2>
              <label>Trip budget ({selectedTrip.currency})<input type="number" min="0" required value={budgetDraft} onChange={(event) => setBudgetDrafts((current) => ({ ...current, [selectedTrip.id]: event.target.value }))} /></label>
              <button className="button button-primary form-submit" disabled={submitting}>{submitting ? 'Saving…' : 'Update budget'}</button>
            </form>
            <form className="preference-form" onSubmit={addExpense}>
              <h2>Record an expense</h2>
              <div className="form-grid">
                <label>Category<select value={expenseForm.category} onChange={(event) => setExpenseForm((current) => ({ ...current, category: event.target.value }))}>{['Transport', 'Accommodation', 'Food', 'Activities', 'Shopping', 'Other'].map((category) => <option key={category}>{category}</option>)}</select></label>
                <label>Amount ({selectedTrip.currency})<input type="number" min="0.01" step="0.01" required value={expenseForm.amount} onChange={(event) => setExpenseForm((current) => ({ ...current, amount: event.target.value }))} /></label>
                <label>Date<input type="date" value={expenseForm.expense_date} onChange={(event) => setExpenseForm((current) => ({ ...current, expense_date: event.target.value }))} /></label>
                <label>Description<input maxLength="240" value={expenseForm.description} onChange={(event) => setExpenseForm((current) => ({ ...current, description: event.target.value }))} /></label>
              </div>
              <button className="button button-primary form-submit" disabled={submitting}>{submitting ? 'Saving…' : 'Add expense'}</button>
            </form>
          </div>
          {expensesLoading && <div className="page-loading"><LoaderCircle className="spin" /> Loading expenses</div>}
          {!expensesLoading && expenses.length === 0 && <div className="empty-state"><h2>No expenses recorded</h2><p>Add expenses to track the trip budget.</p></div>}
          {!expensesLoading && expenses.length > 0 && (
            <div className="expense-list">
              {expenses.map((expense) => (
                <article className="expense-row" key={expense.id}>
                  <div><strong>{expense.category}</strong><p>{expense.description || 'No description'} · {formatDate(expense.expense_date)}</p></div>
                  <strong>{selectedTrip.currency} {Number(expense.amount).toLocaleString()}</strong>
                  <button className="button button-danger" onClick={() => deleteExpense(expense)} disabled={submitting}>Delete</button>
                </article>
              ))}
            </div>
          )}
        </>
      )}
    </section>
  )
}

export default function App() {
  const [language, setLanguage] = useState(() => {
    const saved = window.localStorage.getItem('wayfinder-language')
    return Object.hasOwn(languageNames, saved) ? saved : 'en'
  })
  const changeLanguage = (value) => {
    setLanguage(value)
    window.localStorage.setItem('wayfinder-language', value)
  }

  return (
    <LanguageContext.Provider value={{ language, setLanguage: changeLanguage }}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<AuthPage />} />
          <Route path="/register" element={<AuthPage register />} />
          <Route path="/explore" element={<PublicExplore />} />
          <Route element={<ProtectedShell />}>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/dashboard/trips/:tripId" element={<TripDetail />} />
            <Route path="/plan" element={<PlanTrip />} />
            <Route path="/budget" element={<Budget />} />
          </Route>
          <Route path="*" element={<main className="not-found"><h1>404</h1><p>This journey does not exist.</p><Link className="button button-primary" to="/">Back home</Link></main>} />
        </Routes>
      </BrowserRouter>
    </LanguageContext.Provider>
  )
}
