import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import businessImage from './assets/hero-business.jpg'
import healthcareImage from './assets/hero-healthcare.jpg'
import engineeringImage from './assets/hero-engineering.jpg'
import teamImage from './assets/hero-team.jpg'
import executiveImage from './assets/hero-executive.jpg'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || '/api'

const HERO_SLIDES = [
  {
    image: businessImage,
    alt: 'Deux professionnelles échangent autour d’une table dans un bureau',
    title: 'Cadres & recrutement',
    description: 'Des échanges professionnels qui ouvrent de nouvelles perspectives.',
    popupTitle: 'Rencontre professionnelle',
    popupText: 'Le talent au centre',
  },
  {
    image: healthcareImage,
    alt: 'Un médecin en blouse blanche, stéthoscope autour du cou',
    title: 'Santé & bien-être',
    description: 'Les professionnels qui font avancer les métiers du soin.',
    popupTitle: 'Secteur santé',
    popupText: 'Des profils engagés',
  },
  {
    image: engineeringImage,
    alt: 'Une ingénieure travaille sur un équipement dans un atelier industriel',
    title: 'Ingénierie & industrie',
    description: 'Des compétences techniques au service de projets concrets.',
    popupTitle: 'Expertise technique',
    popupText: 'Des idées qui prennent forme',
  },
  {
    image: teamImage,
    alt: 'Une équipe de professionnels collabore autour de plusieurs ordinateurs',
    title: 'Technologie & innovation',
    description: 'Des équipes qui imaginent et construisent les solutions de demain.',
    popupTitle: 'Équipe en action',
    popupText: 'La collaboration fait la différence',
  },
  {
    image: executiveImage,
    alt: 'Portrait d’une professionnelle en veste grise dans un environnement de bureau',
    title: 'Chaque profil a sa place',
    description: 'Valorisez votre parcours, quel que soit votre domaine.',
    popupTitle: 'Profil mis en lumière',
    popupText: 'Votre expérience compte',
  },
]

const EDUCATION_STAGES = [
  { level: 'Bac+2', key: 'bac2', title: 'Bac+2' },
  { level: 'Bac+3', key: 'bac3', title: 'Bac+3 · Licence' },
  { level: 'Bac+5', key: 'bac5', title: 'Bac+5 · Master' },
]

const EDUCATION_STAGE_COUNTS = { 'Bac+2': 1, 'Bac+3': 2, 'Bac+5': 3 }

async function request(path, { token, ...options } = {}) {
  const headers = new Headers(options.headers || {})
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (options.body && !(options.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }

  const response = await fetch(`${API_URL}${path}`, { ...options, headers })
  const contentType = response.headers.get('content-type') || ''
  const body = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    const detail = typeof body === 'object' && body !== null
      ? body.detail || body.message
      : body
    throw new Error(detail || `Erreur HTTP ${response.status}`)
  }
  return body
}

function uploadRequest(path, { method, token, body, onProgress }) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open(method, `${API_URL}${path}`)
    if (token) xhr.setRequestHeader('Authorization', `Bearer ${token}`)

    xhr.upload.addEventListener('progress', (event) => {
      onProgress(event.lengthComputable
        ? Math.round((event.loaded / event.total) * 100)
        : null)
    })
    xhr.addEventListener('load', () => {
      const contentType = xhr.getResponseHeader('content-type') || ''
      let responseBody = xhr.responseText
      if (contentType.includes('application/json')) {
        try {
          responseBody = JSON.parse(xhr.responseText)
        } catch {
          reject(new Error('La réponse du serveur est invalide.'))
          return
        }
      }

      if (xhr.status < 200 || xhr.status >= 300) {
        let detail = typeof responseBody === 'object' && responseBody !== null
          ? responseBody.detail || responseBody.message
          : responseBody
        if (Array.isArray(detail)) {
          detail = detail.map((issue) => issue.msg || JSON.stringify(issue)).join(' ')
        }
        reject(new Error(typeof detail === 'string' && detail ? detail : `Erreur HTTP ${xhr.status}`))
        return
      }
      resolve(responseBody)
    })
    xhr.addEventListener('error', () => reject(new Error("Échec de l'envoi. Vérifiez votre connexion puis réessayez.")))
    xhr.addEventListener('abort', () => reject(new Error("L'envoi a été interrompu. Veuillez réessayer.")))
    xhr.send(body)
  })
}

function getErrorMessage(error) {
  return error instanceof Error ? error.message : 'Une erreur inattendue est survenue.'
}

function readStoredUser() {
  try {
    return JSON.parse(localStorage.getItem('talentbridge_user') || 'null')
  } catch {
    return null
  }
}

function getInitialTheme() {
  const savedTheme = localStorage.getItem('talentbridge_theme')
  const theme = savedTheme === 'light' || savedTheme === 'dark'
    ? savedTheme
    : window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  document.documentElement.dataset.theme = theme
  return theme
}

function HeroCarousel() {
  const [activeSlide, setActiveSlide] = useState(0)
  const [isPaused, setIsPaused] = useState(false)

  useEffect(() => {
    if (isPaused || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return undefined
    const timer = window.setInterval(() => {
      setActiveSlide((current) => (current + 1) % HERO_SLIDES.length)
    }, 5600)
    return () => window.clearInterval(timer)
  }, [isPaused])

  return (
    <div className="hero-carousel" role="region" aria-label="Carrousel des opportunités">
      <div className="hero-carousel-stage">
        {HERO_SLIDES.map((slide, index) => (
          <div
            className={`hero-slide${index === activeSlide ? ' is-active' : ''}`}
            key={slide.title}
            aria-hidden={index !== activeSlide}
          >
            <img src={slide.image} alt={slide.alt} />
            <div className={`hero-floating-note hero-floating-note-${index + 1}`} aria-hidden="true">
              <span className="hero-floating-icon">✦</span>
              <span><strong>{slide.popupTitle}</strong><small>{slide.popupText}</small></span>
            </div>
            <div className="hero-slide-caption">
              <span>VOTRE AVENIR, EN MOUVEMENT</span>
              <strong>{slide.title}</strong>
              <p>{slide.description}</p>
            </div>
          </div>
        ))}
      </div>
      <div className="hero-carousel-controls">
        <button
          className="hero-carousel-toggle"
          type="button"
          aria-label={isPaused ? 'Relancer le carrousel' : 'Mettre le carrousel en pause'}
          onClick={() => setIsPaused((paused) => !paused)}
        >
          {isPaused ? '▶' : 'Ⅱ'}
        </button>
        <span className="hero-carousel-count">
          {String(activeSlide + 1).padStart(2, '0')} <i>/</i> {String(HERO_SLIDES.length).padStart(2, '0')}
        </span>
        <div className="hero-carousel-dots" aria-label="Choisir une image">
          {HERO_SLIDES.map((slide, index) => (
            <button
              aria-label={`Afficher l’image ${index + 1} : ${slide.title}`}
              aria-pressed={index === activeSlide}
              className={index === activeSlide ? 'is-active' : ''}
              key={slide.title}
              onClick={() => setActiveSlide(index)}
              type="button"
            />
          ))}
        </div>
      </div>
    </div>
  )
}

function App() {
  const [token, setToken] = useState(() => localStorage.getItem('talentbridge_token'))
  const [theme, setTheme] = useState(getInitialTheme)
  const [user, setUser] = useState(readStoredUser)
  const [page, setPage] = useState('jobs')
  const [jobs, setJobs] = useState([])
  const [notice, setNotice] = useState(null)
  const [authOpen, setAuthOpen] = useState(false)
  const [authMode, setAuthMode] = useState('login')
  const [selectedJob, setSelectedJob] = useState(null)
  const [selectedOffer, setSelectedOffer] = useState(null)
  const [applicationBusy, setApplicationBusy] = useState(false)
  const [applicationUploadProgress, setApplicationUploadProgress] = useState(null)
  const [applicationUploadError, setApplicationUploadError] = useState('')
  const [query, setQuery] = useState('')
  const [profile, setProfile] = useState(null)
  const [applications, setApplications] = useState([])
  const [selectedResult, setSelectedResult] = useState(null)
  const jobGridRef = useRef(null)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('talentbridge_theme', theme)
  }, [theme])

  const loadWorkspace = useCallback(async (activeToken, activeUser) => {
    if (!activeToken || !activeUser) return
    try {
      if (activeUser.role === 'candidate') {
        const [profileResponse, applicationResponse] = await Promise.all([
          request('/candidate/profile', { token: activeToken }),
          request('/candidate/applications', { token: activeToken }),
        ])
        setProfile(profileResponse.profile)
        setApplications(applicationResponse)
      } else if (activeUser.role === 'admin') {
        setApplications(await request('/admin/applications', { token: activeToken }))
      }
    } catch (error) {
      setNotice({ type: 'error', text: `Impossible de charger votre espace : ${getErrorMessage(error)}` })
    }
  }, [])
  const refreshWorkspace = useCallback(() => loadWorkspace(token, user), [loadWorkspace, token, user])
  const refreshCandidateApplications = useCallback(async () => {
    if (!token) return
    try {
      setApplications(await request('/candidate/applications', { token }))
    } catch (error) {
      setNotice({ type: 'error', text: `Impossible d’actualiser les candidatures : ${getErrorMessage(error)}` })
    }
  }, [token])
  const reportError = useCallback((error) => {
    setNotice({ type: 'error', text: getErrorMessage(error) })
  }, [])
  const reportSuccess = useCallback((text) => {
    setNotice({ type: 'success', text })
  }, [])
  const handleOfferSaved = useCallback((text) => {
    setNotice({ type: 'success', text })
    setPage('jobs')
    request('/jobs')
      .then(setJobs)
      .catch((error) => setNotice({ type: 'error', text: `Offre enregistrée, mais impossible d’actualiser la page : ${getErrorMessage(error)}` }))
  }, [])

  useEffect(() => {
    request('/jobs')
      .then(setJobs)
      .catch((error) => setNotice({ type: 'error', text: `Impossible de charger les offres : ${getErrorMessage(error)}` }))
  }, [])

  useEffect(() => {
    if (!token) return
    request('/auth/me', { token })
      .then((activeUser) => {
        loadWorkspace(token, activeUser)
      })
      .catch(() => {
        localStorage.removeItem('talentbridge_token')
        localStorage.removeItem('talentbridge_user')
        setToken(null)
        setUser(null)
      })
  }, [token, loadWorkspace])

  const filteredJobs = useMemo(() => {
    const normalizedQuery = query.trim().toLocaleLowerCase('fr')
    if (!normalizedQuery) return jobs
    return jobs.filter((job) => [
      job.title,
      job.description,
      job.location,
      ...(job.required_skills || job.requirements?.required_skills || []),
    ].join(' ').toLocaleLowerCase('fr').includes(normalizedQuery))
  }, [jobs, query])

  useEffect(() => {
    const grid = jobGridRef.current
    if (!grid) return undefined

    const cards = Array.from(grid.querySelectorAll('.job-card'))
    cards.forEach((card) => {
      card.classList.remove('is-visible')
      card.style.removeProperty('--reveal-delay')
    })
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !('IntersectionObserver' in window)) {
      cards.forEach((card) => card.classList.add('is-visible'))
      return undefined
    }

    const cardOrder = new Map(cards.map((card, index) => [card, index]))
    const observer = new IntersectionObserver((entries) => {
      const visibleEntries = entries
        .filter((entry) => entry.isIntersecting)
        .sort((left, right) => cardOrder.get(left.target) - cardOrder.get(right.target))
      visibleEntries.forEach((entry, index) => {
        entry.target.style.setProperty('--reveal-delay', `${index * 240}ms`)
        entry.target.classList.add('is-visible')
        observer.unobserve(entry.target)
      })
    }, { threshold: 0.12, rootMargin: '0px 0px -32px 0px' })
    cards.forEach((card) => observer.observe(card))
    return () => observer.disconnect()
  }, [filteredJobs, page])

  function handleAuthenticated(result) {
    localStorage.setItem('talentbridge_token', result.access_token)
    localStorage.setItem('talentbridge_user', JSON.stringify(result.user))
    setToken(result.access_token)
    setUser(result.user)
    setAuthOpen(false)
    setPage(result.user.role === 'admin' ? 'admin' : 'jobs')
    setNotice({ type: 'success', text: `Bienvenue, ${result.user.full_name}.` })
    loadWorkspace(result.access_token, result.user)
  }

  function logout() {
    localStorage.removeItem('talentbridge_token')
    localStorage.removeItem('talentbridge_user')
    setToken(null)
    setUser(null)
    setProfile(null)
    setApplications([])
    setSelectedResult(null)
    setPage('jobs')
    setNotice({ type: 'success', text: 'Vous êtes déconnecté.' })
  }

  function startApplication(job) {
    setApplicationUploadProgress(null)
    setApplicationUploadError('')
    if (!user) {
      setSelectedJob(job)
      setAuthMode('login')
      setAuthOpen(true)
      return
    }
    if (user.role !== 'candidate') {
      setNotice({ type: 'error', text: 'Seuls les candidats peuvent postuler à une offre.' })
      return
    }
    setSelectedJob(job)
  }

  async function submitApplication(event) {
    event.preventDefault()
    if (applicationBusy) return
    const form = new FormData()
    form.set('job_id', String(selectedJob.id))
    form.set('cv', event.currentTarget.elements.cv.files[0])
    setApplicationBusy(true)
    setApplicationUploadProgress(0)
    setApplicationUploadError('')
    try {
      const result = await uploadRequest('/applications', {
        method: 'POST',
        body: form,
        token,
        onProgress: setApplicationUploadProgress,
      })
      setSelectedJob(null)
      const emailNotice = result.email_notifications === 'queued'
        ? 'Une confirmation candidat et une notification recruteur ont été programmées.'
        : result.email_notifications === 'candidate_queued'
          ? 'La confirmation candidat est programmée, mais l’adresse de notification recruteur manque.'
          : 'Les notifications e-mail ne sont pas configurées.'
      setNotice({ type: 'success', text: `Votre candidature a été envoyée. ${emailNotice}` })
      setPage('jobs')
      await loadWorkspace(token, user)
    } catch (error) {
      const message = getErrorMessage(error)
      setApplicationUploadError(message)
      setApplicationUploadProgress(null)
      setNotice({ type: 'error', text: message })
    } finally {
      setApplicationBusy(false)
    }
  }

  async function showCandidateResult(applicationId) {
    try {
      const result = await request(`/candidate/applications/${applicationId}/results`, { token })
      setSelectedResult(result)
    } catch (error) {
      setNotice({ type: 'error', text: getErrorMessage(error) })
    }
  }

  const navItems = user?.role === 'admin'
    ? [{ id: 'admin', label: 'Tableau de bord' }, { id: 'jobs', label: 'Offres publiées' }]
    : user?.role === 'candidate'
      ? [{ id: 'jobs', label: 'Offres d’emploi' }, { id: 'applications', label: 'Mes candidatures' }, { id: 'profile', label: 'Mon profil' }]
      : [{ id: 'jobs', label: 'Offres d’emploi' }]

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" onClick={(event) => { event.preventDefault(); setPage(user?.role === 'admin' ? 'admin' : 'jobs') }}>
          <span className="brand-mark">T</span>
          <span>talent<span className="brand-accent">bridge</span></span>
        </a>
        <nav className="main-nav" aria-label="Navigation principale">
          {navItems.map((item) => (
            <button key={item.id} className={`nav-link ${page === item.id ? 'active' : ''}`} onClick={() => {
              setPage(item.id)
              if (item.id === 'jobs') {
                request('/jobs').then(setJobs).catch((error) => setNotice({ type: 'error', text: getErrorMessage(error) }))
              }
            }}>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="account-area">
          <button
            className="theme-toggle"
            type="button"
            aria-label={`Passer au mode ${theme === 'dark' ? 'clair' : 'sombre'}`}
            aria-pressed={theme === 'dark'}
            onClick={() => setTheme((current) => current === 'dark' ? 'light' : 'dark')}
          >
            <span className="theme-toggle-icon" aria-hidden="true">{theme === 'dark' ? '☀' : '☾'}</span>
            <span className="theme-toggle-label">{theme === 'dark' ? 'Clair' : 'Sombre'}</span>
          </button>
          {user ? (
            <>
              <span className="user-greeting">{user.full_name}</span>
              <button className="button button-outline button-small" onClick={logout}>Déconnexion</button>
            </>
          ) : (
            <>
              <button className="button button-quiet button-small" onClick={() => { setAuthMode('login'); setAuthOpen(true) }}>Connexion</button>
              <button className="button button-primary button-small" onClick={() => { setAuthMode('register'); setAuthOpen(true) }}>Créer un compte</button>
            </>
          )}
        </div>
      </header>

      <main>
        {notice && (
          <div className={`notice notice-${notice.type}`} role="status">
            <span>{notice.text}</span>
            <button aria-label="Fermer le message" onClick={() => setNotice(null)}>×</button>
          </div>
        )}

        {page === 'jobs' && (
          <section className="page-section">
            <div className="hero-panel">
              <HeroCarousel />
              <div className="hero-copy">
                <span className="eyebrow"><span className="eyebrow-dot" /> TALENTBRIDGE · CARRIÈRES</span>
                <h1>Trouvez le poste qui<br /><em>vous ressemble.</em></h1>
                <p>Des opportunités soigneusement sélectionnées pour accompagner la prochaine étape de votre parcours.</p>
                <div className="hero-stats">
                  <div><strong>{jobs.length.toString().padStart(2, '0')}</strong><span>offres ouvertes</span></div>
                  <span className="stat-divider" />
                  <div><strong>100%</strong><span>candidatures suivies</span></div>
                </div>
              </div>
            </div>

            <div className="section-heading jobs-heading">
              <div>
                <span className="eyebrow">LES OPPORTUNITÉS</span>
                <h2>Offres à la une<span className="heading-period">.</span></h2>
              </div>
              <label className="search-box">
                <span aria-hidden="true">⌕</span>
                <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Poste, compétence, ville..." aria-label="Rechercher une offre" />
                <kbd>/</kbd>
              </label>
            </div>
            {filteredJobs.length ? (
              <div className="job-grid scroll-reveal" ref={jobGridRef}>
                {filteredJobs.map((job, index) => (
                  <JobCard
                    key={job.id}
                    job={job}
                    index={index}
                    onApply={startApplication}
                    onSelect={setSelectedOffer}
                  />
                ))}
              </div>
            ) : (
              <div className="empty-state">
                <span className="empty-icon">⌕</span>
                <h3>Aucune offre trouvée</h3>
                <p>Essayez un autre mot-clé ou revenez bientôt consulter les nouvelles opportunités.</p>
              </div>
            )}
          </section>
        )}

        {page === 'profile' && user?.role === 'candidate' && (
          <ProfilePage
            token={token}
            profile={profile}
            user={user}
            onSaved={(updatedProfile, updatedUser) => {
              setProfile(updatedProfile)
              setUser(updatedUser)
              localStorage.setItem('talentbridge_user', JSON.stringify(updatedUser))
              setNotice({ type: 'success', text: 'Votre profil et vos documents ont été enregistrés.' })
              setPage('jobs')
            }}
            onError={(error) => setNotice({ type: 'error', text: getErrorMessage(error) })}
          />
        )}

        {page === 'applications' && user?.role === 'candidate' && (
          <CandidateApplications
            applications={applications}
            token={token}
            onRefresh={refreshCandidateApplications}
            onShowResult={showCandidateResult}
          />
        )}

        {page === 'admin' && user?.role === 'admin' && (
          <AdminDashboard
            token={token}
            applications={applications}
            onRefresh={refreshWorkspace}
            onError={reportError}
            onSuccess={reportSuccess}
            onOfferSaved={handleOfferSaved}
          />
        )}
      </main>

      <footer className="footer">
        <a className="brand footer-brand" href="#" onClick={(event) => { event.preventDefault(); setPage('jobs') }}>
          <span className="brand-mark">T</span><span>talent<span className="brand-accent">bridge</span></span>
        </a>
        <span>Une rencontre juste entre les talents et les opportunités.</span>
        <span>© 2025 TalentBridge</span>
      </footer>

      {authOpen && (
        <AuthModal
          mode={authMode}
          onModeChange={setAuthMode}
          onClose={() => setAuthOpen(false)}
          onAuthenticated={handleAuthenticated}
          onError={(error) => setNotice({ type: 'error', text: getErrorMessage(error) })}
        />
      )}

      {selectedOffer && (
        <Modal title="Détail de l’offre" onClose={() => setSelectedOffer(null)} wide>
          <JobDetails
            job={selectedOffer}
            user={user}
            onApply={() => {
              const job = selectedOffer
              setSelectedOffer(null)
              startApplication(job)
            }}
          />
        </Modal>
      )}

      {selectedJob && user?.role === 'candidate' && (
        <Modal
          title="Postuler à cette offre"
          onClose={() => setSelectedJob(null)}
          closeDisabled={applicationBusy}
        >
          <div className="apply-job-summary">
            <span className="company-avatar">{selectedJob.title?.slice(0, 1) || 'T'}</span>
            <div><strong>{selectedJob.title}</strong><span>{selectedJob.location || 'Maroc'} · {selectedJob.employment_type || 'CDI'}</span></div>
          </div>
          <p className="form-intro">Vos diplômes et votre CIN seront repris depuis votre profil. Ajoutez votre CV au format PDF pour envoyer votre candidature.</p>
          {applicationBusy && <UploadProgress progress={applicationUploadProgress} label="Envoi du CV et de votre candidature…" />}
          {applicationUploadError && !applicationBusy && <div className="upload-error" role="alert">{applicationUploadError}</div>}
          {profile ? (
            <form className="form-stack" onSubmit={submitApplication}>
              <FileField label="CV (PDF)" name="cv" required accept=".pdf,application/pdf" />
              <div className="form-actions">
                <button className="button button-outline" type="button" disabled={applicationBusy} onClick={() => setSelectedJob(null)}>Annuler</button>
                <button className="button button-primary" type="submit" disabled={applicationBusy}>
                  {applicationBusy ? 'Envoi en cours…' : 'Envoyer ma candidature'} <span>→</span>
                </button>
              </div>
            </form>
          ) : (
            <div className="profile-needed">
              <p>Complétez d’abord votre profil candidat et ajoutez les diplômes requis ainsi que votre CIN.</p>
              <button className="button button-primary" onClick={() => { setSelectedJob(null); setPage('profile') }}>Compléter mon profil <span>→</span></button>
            </div>
          )}
        </Modal>
      )}

      {selectedResult && (
        <Modal title="Résultats de l’analyse" onClose={() => setSelectedResult(null)} wide>
          <ResultDetails result={selectedResult.results} status={selectedResult.status} />
        </Modal>
      )}
    </div>
  )
}

function JobCard({ job, index, onApply, onSelect }) {
  const requirements = job.requirements || {}
  const skills = job.required_skills?.length
    ? job.required_skills
    : requirements.required_skills || []
  return (
    <article
      className="job-card"
      onClick={() => onSelect(job)}
    >
      <div className="job-card-top">
        <span className={`company-avatar avatar-${index % 4}`}>{job.title?.slice(0, 1) || 'T'}</span>
        <span className="job-type">{job.employment_type || 'CDI'}</span>
      </div>
      <h3>{job.title}</h3>
      <p className="job-location"><span>⌖</span> {job.location || 'Maroc'} <i /> Publié récemment</p>
      <p className="job-description">{job.description || 'Rejoignez une équipe ambitieuse et contribuez à des projets qui font la différence.'}</p>
      <div className="job-tags">
        {skills.slice(0, 3).map((skill) => <span key={skill}>{skill}</span>)}
        {skills.length > 3 && <span>+{skills.length - 3}</span>}
      </div>
      <div className="job-card-bottom">
        <span>{job.min_experience_years ?? requirements.min_experience_years ?? 0}+ ans d’expérience</span>
        <div className="job-card-actions">
          <button
            className="job-details-link"
            onClick={(event) => {
              event.stopPropagation()
              onSelect(job)
            }}
          >
            Détails <span>↗</span>
          </button>
          <button
            className="button button-dark button-small"
            onClick={(event) => {
              event.stopPropagation()
              onApply(job)
            }}
          >
            Postuler <span>↗</span>
          </button>
        </div>
      </div>
    </article>
  )
}

function JobDetails({ job, user, onApply }) {
  const requirements = job.requirements || {}
  const requiredSkills = job.required_skills?.length
    ? job.required_skills
    : requirements.required_skills || []
  const preferredSkills = job.preferred_skills?.length
    ? job.preferred_skills
    : requirements.preferred_skills || []
  const languages = job.languages?.length
    ? job.languages
    : requirements.languages || []
  const experience = job.min_experience_years ?? requirements.min_experience_years ?? 0
  const requiredDegree = job.required_degree || requirements.required_degree
  const canApply = !user || user.role === 'candidate'

  return (
    <div className="job-details">
      <div className="job-details-heading">
        <span className="company-avatar">{job.title?.slice(0, 1) || 'T'}</span>
        <div>
          <span className="eyebrow">OPPORTUNITÉ TALENTBRIDGE</span>
          <h3>{job.title}</h3>
          <p>{job.location || requirements.location || 'Maroc'} <i /> {job.employment_type || requirements.employment_type || 'CDI'}</p>
        </div>
      </div>

      <div className="job-details-facts">
        <div><span className="eyebrow">EXPÉRIENCE</span><strong>{experience}+ ans</strong></div>
        <div><span className="eyebrow">CONTRAT</span><strong>{job.employment_type || requirements.employment_type || 'CDI'}</strong></div>
        <div><span className="eyebrow">LOCALISATION</span><strong>{job.location || requirements.location || 'Maroc'}</strong></div>
      </div>

      <section className="job-detail-section">
        <span className="eyebrow">À PROPOS DU POSTE</span>
        <p className="job-detail-description">
          {job.description || 'Rejoignez une équipe ambitieuse et contribuez à des projets qui font la différence.'}
        </p>
      </section>

      {(requiredDegree || requiredSkills.length > 0 || preferredSkills.length > 0 || languages.length > 0) && (
        <section className="job-detail-section">
          <span className="eyebrow">PROFIL RECHERCHÉ</span>
          {requiredDegree && <p className="job-degree"><strong>Formation :</strong> {requiredDegree}</p>}
          <div className="job-detail-skill-groups">
            {requiredSkills.length > 0 && <SkillGroup title="Compétences requises" skills={requiredSkills} />}
            {preferredSkills.length > 0 && <SkillGroup title="Atouts appréciés" skills={preferredSkills} />}
            {languages.length > 0 && <SkillGroup title="Langues" skills={languages} />}
          </div>
        </section>
      )}

      <div className="job-details-footer">
        <span className="muted-note">Prenez le temps de consulter les critères avant de postuler.</span>
        <button className="button button-primary" disabled={!canApply} onClick={onApply}>
          {user?.role === 'admin' ? 'Réservé aux candidats' : user ? 'Postuler à cette offre' : 'Se connecter pour postuler'}
          {canApply && <span>→</span>}
        </button>
      </div>
    </div>
  )
}

function SkillGroup({ title, skills }) {
  return (
    <div className="job-skill-group">
      <strong>{title}</strong>
      <div className="job-tags">{skills.map((skill) => <span key={skill}>{skill}</span>)}</div>
    </div>
  )
}

function AuthModal({ mode, onModeChange, onClose, onAuthenticated, onError }) {
  const [busy, setBusy] = useState(false)
  const [localError, setLocalError] = useState('')
  const isRegister = mode === 'register'

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setLocalError('')
    const form = new FormData(event.currentTarget)
    const data = Object.fromEntries(form.entries())
    try {
      const result = await request(isRegister ? '/auth/register' : '/auth/login', {
        method: 'POST',
        body: JSON.stringify(data),
      })
      onAuthenticated(result)
    } catch (error) {
      setLocalError(getErrorMessage(error))
      onError(error)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Modal title={isRegister ? 'Créer un compte candidat' : 'Bon retour parmi nous'} onClose={onClose}>
      <p className="form-intro">{isRegister ? 'Créez votre espace pour enregistrer vos candidatures et suivre leur évolution.' : 'Connectez-vous pour accéder à votre espace TalentBridge.'}</p>
      {localError && <div className="notice notice-error">{localError}</div>}
      <form className="form-stack" onSubmit={submit}>
        {isRegister && <TextField label="Nom complet" name="full_name" required minLength="2" autoComplete="name" />}
        <TextField label="Adresse e-mail" name="email" type="email" required autoComplete="email" />
        <TextField label="Mot de passe" name="password" type="password" required minLength={isRegister ? '8' : undefined} autoComplete={isRegister ? 'new-password' : 'current-password'} />
        <button className="button button-primary button-wide" type="submit" disabled={busy}>
          {busy ? 'Veuillez patienter…' : isRegister ? 'Créer mon compte' : 'Me connecter'} <span>→</span>
        </button>
      </form>
      <p className="auth-switch">
        {isRegister ? 'Vous avez déjà un compte ?' : 'Vous n’avez pas encore de compte ?'}
        <button onClick={() => { onModeChange(isRegister ? 'login' : 'register'); setLocalError('') }}>
          {isRegister ? 'Se connecter' : 'Créer un compte'}
        </button>
      </p>
    </Modal>
  )
}

function ProfilePage({ token, profile, user, onSaved, onError }) {
  const [busy, setBusy] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(null)
  const [uploadError, setUploadError] = useState('')
  const [level, setLevel] = useState(profile?.education_level || 'Bac+2')
  const [educationOverrides, setEducationOverrides] = useState(null)
  const educationDetails = educationOverrides ?? profile?.education_details ?? []

  const visibleEducationStages = EDUCATION_STAGES.slice(0, EDUCATION_STAGE_COUNTS[level])
  const diplomaFields = {
    'Bac+2': [['diploma_bac2', 'Diplôme Bac+2']],
    'Bac+3': [['diploma_bac2', 'Diplôme Bac+2'], ['diploma_licence', 'Diplôme Licence']],
    'Bac+5': [['diploma_bac2', 'Diplôme Bac+2'], ['diploma_licence', 'Diplôme Licence'], ['diploma_master', 'Diplôme Master Bac+5']],
  }[level]

  async function submit(event) {
    event.preventDefault()
    if (busy) return
    setBusy(true)
    setUploadProgress(0)
    setUploadError('')
    const form = new FormData(event.currentTarget)
    const educationPayload = visibleEducationStages.map((stage) => ({
      level: stage.level,
      institution: String(form.get(`school_${stage.key}`) || '').trim(),
      diploma: String(form.get(`degree_${stage.key}`) || '').trim(),
      graduation_year: Number(form.get(`year_${stage.key}`)),
    }))
    form.set('education_details', JSON.stringify(educationPayload))
    try {
      const result = await uploadRequest('/candidate/profile', {
        method: 'PUT',
        body: form,
        token,
        onProgress: setUploadProgress,
      })
      onSaved(result.profile, result.user || user)
    } catch (error) {
      setUploadError(getErrorMessage(error))
      onError(error)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="page-section content-page">
      <PageIntro eyebrow="ESPACE CANDIDAT" title="Mon profil." description="Quelques informations pour préparer vos prochaines candidatures." />
      <form className="panel profile-form" onSubmit={submit}>
        <div className="panel-heading"><div><span className="eyebrow">INFORMATIONS PERSONNELLES</span><h2>Votre profil</h2></div><span className="panel-step">01 <i>/ 02</i></span></div>
        <div className="form-grid">
          <TextField label="Prénom" name="first_name" defaultValue={profile?.first_name || ''} required />
          <TextField label="Nom" name="last_name" defaultValue={profile?.last_name || ''} required />
          <TextField label="Téléphone" name="phone" type="tel" defaultValue={profile?.phone || ''} required />
          <TextField label="Date de naissance" name="birth_date" type="date" defaultValue={profile?.birth_date || ''} required />
          <label className="field"><span>Genre</span><select name="gender" defaultValue={profile?.gender || ''} required><option value="" disabled>Choisir une option</option><option value="Femme">Femme</option><option value="Homme">Homme</option><option value="Autre">Autre</option><option value="Non renseigné">Préfère ne pas préciser</option></select></label>
          <TextField label="Nationalité" name="nationality" defaultValue={profile?.nationality || ''} required />
          <TextField label="Ville" name="city" defaultValue={profile?.city || ''} required />
          <TextField label="Adresse (facultatif)" name="address" defaultValue={profile?.address || ''} />
        </div>
        <div className="panel-heading sub-heading"><div><span className="eyebrow">PARCOURS ACADÉMIQUE</span><h2>Votre formation</h2></div><span className="panel-step">02 <i>/ 02</i></span></div>
        <div className="form-grid">
          <label className="field"><span>Niveau d’études</span><select name="education_level" value={level} onChange={(event) => setLevel(event.target.value)} required><option>Bac+2</option><option>Bac+3</option><option>Bac+5</option></select></label>
        </div>
        <p className="education-hint">
          {level === 'Bac+2'
            ? 'Renseignez votre diplôme Bac+2.'
            : `Indiquez les informations de chaque diplôme obtenu jusqu’au niveau ${level}.`}
        </p>
        <div className="education-stage-list">
          {visibleEducationStages.map((stage, index) => {
            const details = educationDetails.find((item) => item.level === stage.level) || {}
            const updateDetails = (field, value) => {
              setEducationOverrides((overrides) => {
                const current = overrides ?? profile?.education_details ?? []
                const existing = current.find((item) => item.level === stage.level) || { level: stage.level }
                return [
                  ...current.filter((item) => item.level !== stage.level),
                  { ...existing, [field]: value },
                ]
              })
            }
            return (
              <section className="education-stage" key={stage.level}>
                <div className="education-stage-heading">
                  <span>{String(index + 1).padStart(2, '0')}</span>
                  <h3>{stage.title}</h3>
                </div>
                <div className="form-grid">
                  <TextField
                    label="École / établissement"
                    name={`school_${stage.key}`}
                    value={details.institution || ''}
                    onChange={(event) => updateDetails('institution', event.target.value)}
                    required
                  />
                  <TextField
                    label="Diplôme obtenu"
                    name={`degree_${stage.key}`}
                    value={details.diploma || ''}
                    onChange={(event) => updateDetails('diploma', event.target.value)}
                    required
                  />
                  <TextField
                    label="Année d’obtention"
                    name={`year_${stage.key}`}
                    type="number"
                    min="1950"
                    max="2100"
                    value={details.graduation_year || ''}
                    onChange={(event) => updateDetails('graduation_year', event.target.value)}
                    required
                  />
                </div>
              </section>
            )
          })}
        </div>
        <div className="document-upload-section">
          <span className="eyebrow">DOCUMENTS JUSTIFICATIFS</span>
          <p>Ajoutez les diplômes requis et une CIN. Ces documents privés sont accessibles uniquement par vous et le recruteur concerné.</p>
          <div className="form-grid">
            {diplomaFields.map(([name, label]) => (
              <FileField key={name} name={name} label={label} accept=".pdf,application/pdf" currentFile={profile?.documents?.[name]} required={!profile?.documents?.[name]} />
            ))}
            <FileField name="cin" label="Carte d’identité nationale (CIN)" accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg" currentFile={profile?.documents?.cin} required={!profile?.documents?.cin} />
          </div>
          <div className="document-downloads">
            {Object.entries(profile?.documents || {}).map(([type, filename]) => (
              <DownloadButton
                key={type}
                token={token}
                path={`/candidate/documents/${type}`}
                filename={filename}
                label={`Télécharger ${type === 'cin' ? 'la CIN' : 'le diplôme'}`}
              />
            ))}
          </div>
          {busy && <UploadProgress progress={uploadProgress} label="Envoi du profil et des documents…" />}
          {uploadError && !busy && <div className="upload-error" role="alert">{uploadError}</div>}
        </div>
        <div className="form-actions"><span className="muted-note">Les champs marqués sont nécessaires pour postuler.</span><button className="button button-primary" type="submit" disabled={busy}>{busy ? 'Enregistrement…' : 'Enregistrer mon profil'} <span>→</span></button></div>
      </form>
    </section>
  )
}

function CandidateApplications({ applications, token, onRefresh, onShowResult }) {
  const hasOutstanding = applications.some((application) => ['pending', 'processing'].includes(application.status))
  useEffect(() => {
    if (!hasOutstanding) return undefined
    const timer = window.setInterval(() => { onRefresh() }, 3000)
    return () => window.clearInterval(timer)
  }, [hasOutstanding, onRefresh])

  return (
    <section className="page-section content-page">
      <PageIntro eyebrow="ESPACE CANDIDAT" title="Mes candidatures." description="Suivez ici l’avancement de vos dossiers et consultez les résultats dès qu’ils sont disponibles." />
      {applications.length ? (
        <div className="application-list">
          {applications.map((application) => (
            <article className="application-row" key={application.id}>
              <div className="application-icon">↗</div>
              <div className="application-main"><span className="eyebrow">CANDIDATURE #{application.id}</span><h3>{application.job_title}</h3><span className="application-date">Envoyée le {formatDate(application.created_at)}</span></div>
              <StatusBadge status={application.status} />
                  <DownloadButton token={token} path={`/candidate/applications/${application.id}/documents/cv`} filename="CV.pdf" label="Mon CV" />
              {application.status === 'completed' && <button className="button button-outline button-small" onClick={() => onShowResult(application.id)}>Voir les résultats <span>→</span></button>}
              {application.status === 'failed' && <span className="muted-note">Contactez le recruteur pour plus d’informations.</span>}
            </article>
          ))}
        </div>
      ) : (
        <div className="empty-state panel">
          <span className="empty-icon">↗</span><h3>Pas encore de candidature</h3>
          <p>Explorez les offres et postulez à celle qui correspond à votre projet.</p>
        </div>
      )}
    </section>
  )
}

function AdminDashboard({ token, applications, onRefresh, onError, onSuccess, onOfferSaved }) {
  const [tab, setTab] = useState('applications')
  const [busyId, setBusyId] = useState(null)
  const [result, setResult] = useState(null)
  const [documentsFor, setDocumentsFor] = useState(null)

  const hasProcessing = applications.some((application) => application.status === 'processing')
  useEffect(() => {
    if (!hasProcessing) return undefined
    const timer = window.setInterval(() => { onRefresh() }, 2500)
    return () => window.clearInterval(timer)
  }, [hasProcessing, onRefresh])

  async function processApplication(application) {
    setBusyId(application.id)
    try {
      await request(`/admin/applications/${application.id}/process`, { method: 'POST', token })
      onSuccess(`Analyse de la candidature #${application.id} démarrée. Le statut sera actualisé automatiquement.`)
      await onRefresh()
    } catch (error) {
      onError(error)
      await onRefresh()
    } finally {
      setBusyId(null)
    }
  }

  async function openResults(id) {
    try {
      setResult(await request(`/admin/applications/${id}/results`, { token }))
    } catch (error) {
      onError(error)
    }
  }

  return (
    <section className="page-section content-page">
      <PageIntro eyebrow="ESPACE RECRUTEUR" title="Bonjour, recruteur." description="Gérez vos offres et prenez connaissance des candidatures reçues." />
      <div className="stats-grid">
        <StatCard label="Candidatures reçues" value={applications.length} icon="↗" />
        <StatCard label="En attente" value={applications.filter((item) => item.status === 'pending').length} icon="◷" />
        <StatCard label="Analyses terminées" value={applications.filter((item) => item.status === 'completed').length} icon="✓" />
      </div>
      <div className="admin-toolbar">
        <div className="segmented-control">
          <button className={tab === 'applications' ? 'selected' : ''} onClick={() => setTab('applications')}>Candidatures <span>{applications.length}</span></button>
          <button className={tab === 'jobs' ? 'selected' : ''} onClick={() => setTab('jobs')}>Gérer les offres</button>
        </div>
        <button className="button button-outline button-small" onClick={onRefresh}>↻ Actualiser</button>
      </div>
      {tab === 'jobs' ? (
        <JobManager token={token} onError={onError} onSuccess={onSuccess} onOfferSaved={onOfferSaved} />
      ) : (
        applications.length ? (
          <div className="table-wrap">
            <table className="application-table">
              <thead><tr><th>CANDIDAT</th><th>POSTE</th><th>DATE</th><th>STATUT</th><th>ACTIONS</th></tr></thead>
              <tbody>
                {applications.map((application) => (
                  <tr key={application.id}>
                    <td><div className="candidate-cell"><span className="candidate-avatar">{application.candidate_name?.slice(0, 1) || '?'}</span><span><strong>{application.candidate_name}</strong><small>{application.candidate_email}</small></span></div></td>
                    <td>{application.job_title}</td>
                    <td>{formatDate(application.created_at)}</td>
                    <td><StatusBadge status={application.status} /></td>
                    <td className="table-actions">
                      <button className="button button-outline button-small" onClick={() => setDocumentsFor(application)}>Documents</button>
                      {(application.status === 'pending' || application.status === 'failed') && (
                        <button className="button button-primary button-small" disabled={busyId === application.id} onClick={() => processApplication(application)}>
                          {busyId === application.id ? 'Analyse…' : application.status === 'failed' ? 'Relancer' : 'Lancer l’analyse'}
                        </button>
                      )}
                      {application.status === 'completed' && <button className="button button-outline button-small" onClick={() => openResults(application.id)}>Rapport <span>↗</span></button>}
                      {application.status === 'processing' && <span className="muted-note">Analyse en cours…</span>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <div className="empty-state panel"><span className="empty-icon">↗</span><h3>Aucune candidature pour le moment</h3><p>Les dossiers reçus apparaîtront ici.</p></div>
      )}
      {result && <Modal title={`Rapport · Candidature #${result.application_id}`} onClose={() => setResult(null)} wide><ResultDetails result={result.results} status={result.status} error={result.error} /></Modal>}
      {documentsFor && (
        <Modal title={`Documents · Candidature #${documentsFor.id}`} onClose={() => setDocumentsFor(null)}>
          <div className="document-downloads">
            <DownloadButton token={token} path={`/admin/applications/${documentsFor.id}/documents/cv`} filename="CV.pdf" label="Télécharger le CV" />
            <ApplicationDocuments applicationId={documentsFor.id} token={token} />
          </div>
        </Modal>
      )}
    </section>
  )
}

function JobManager({ token, onError, onSuccess, onOfferSaved }) {
  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(true)

  const loadJobs = useCallback(async () => {
    try {
      setJobs(await request('/admin/jobs', { token }))
    } catch (error) {
      onError(error)
    } finally {
      setLoading(false)
    }
  }, [token, onError])

  useEffect(() => {
    let active = true
    request('/admin/jobs', { token })
      .then((loadedJobs) => { if (active) setJobs(loadedJobs) })
      .catch((error) => { if (active) onError(error) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [token, onError])

  async function updateStatus(job, status) {
    try {
      await request(`/admin/jobs/${job.id}`, {
        method: 'PATCH',
        token,
        body: JSON.stringify({ status }),
      })
      onSuccess('Statut de l’offre mis à jour.')
      await loadJobs()
    } catch (error) {
      onError(error)
    }
  }

  return (
    <div className="job-management">
      <CreateJobForm token={token} onCreated={() => onOfferSaved('Offre enregistrée.')} onError={onError} />
      <div className="section-heading admin-jobs-heading"><div><span className="eyebrow">OFFRES DU RECRUTEUR</span><h2>Offres publiées et brouillons<span className="heading-period">.</span></h2></div></div>
      {loading ? <p className="muted-note">Chargement des offres…</p> : jobs.length ? (
        <div className="admin-job-list">
          {jobs.map((job) => (
            <article className="admin-job-row" key={job.id}>
              <div><span className="eyebrow">OFFRE #{job.id}</span><h3>{job.title}</h3><p>{job.location || 'Maroc'} · {job.employment_type || 'CDI'}</p></div>
              <label className="field compact-field"><span>Statut</span><select value={job.status} onChange={(event) => updateStatus(job, event.target.value)}><option value="draft">Brouillon</option><option value="published">Publiée</option><option value="closed">Clôturée</option></select></label>
              <JobEditForm job={job} token={token} onError={onError} onSaved={() => onOfferSaved('Offre modifiée.')} />
            </article>
          ))}
        </div>
      ) : <div className="empty-state panel"><h3>Aucune offre enregistrée</h3><p>Créez une offre puis choisissez de la publier ou de la conserver en brouillon.</p></div>}
    </div>
  )
}

function CreateJobForm({ token, onCreated, onError }) {
  const [busy, setBusy] = useState(false)
  async function submit(event) {
    event.preventDefault()
    const formElement = event.currentTarget
    const form = new FormData(formElement)
    const splitList = (value) => value.split(',').map((item) => item.trim()).filter(Boolean)
    const payload = {
      title: form.get('title'),
      description: form.get('description'),
      required_degree: form.get('required_degree') || null,
      min_experience_years: Number(form.get('min_experience_years') || 0),
      required_skills: splitList(form.get('required_skills') || ''),
      preferred_skills: splitList(form.get('preferred_skills') || ''),
      languages: splitList(form.get('languages') || ''),
      location: form.get('location') || null,
      employment_type: form.get('employment_type') || null,
      status: form.get('status'),
    }
    setBusy(true)
    try {
      await request('/admin/jobs', { method: 'POST', body: JSON.stringify(payload), token })
      formElement.reset()
      onCreated()
    } catch (error) {
      onError(error)
    } finally {
      setBusy(false)
    }
  }
  return (
    <form className="panel create-job-form form-stack" onSubmit={submit}>
      <div className="panel-heading"><div><span className="eyebrow">NOUVELLE OPPORTUNITÉ</span><h2>Créer une offre</h2></div></div>
      <div className="form-grid">
        <TextField label="Intitulé du poste" name="title" required minLength="2" placeholder="Ex. Data Analyst" />
        <TextField label="Diplôme demandé" name="required_degree" placeholder="Ex. Licence en informatique" />
        <TextField label="Expérience minimum (années)" name="min_experience_years" type="number" min="0" step="0.5" defaultValue="0" />
        <TextField label="Langues (séparées par des virgules)" name="languages" placeholder="Français, Anglais" />
        <TextField label="Ville" name="location" placeholder="Ex. Casablanca" />
        <TextField label="Type de contrat" name="employment_type" placeholder="Ex. CDI" />
        <label className="field"><span>Publication</span><select name="status" defaultValue="draft"><option value="draft">Brouillon</option><option value="published">Publier maintenant</option></select></label>
      </div>
      <label className="field"><span>Description du poste</span><textarea name="description" rows="4" placeholder="Décrivez les missions et le contexte du poste…" /></label>
      <label className="field"><span>Compétences obligatoires <small>séparées par des virgules</small></span><input name="required_skills" placeholder="Python, SQL, Analyse de données" /></label>
      <label className="field"><span>Compétences souhaitées <small>séparées par des virgules</small></span><input name="preferred_skills" placeholder="Power BI, Docker" /></label>
      <div className="form-actions"><span className="muted-note">Une offre en brouillon n’est pas visible des candidats.</span><button className="button button-primary" disabled={busy}>{busy ? 'Enregistrement…' : 'Enregistrer l’offre'} <span>→</span></button></div>
    </form>
  )
}

function JobEditForm({ job, token, onError, onSaved }) {
  const [editing, setEditing] = useState(false)
  const [busy, setBusy] = useState(false)

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const splitList = (value) => value.split(',').map((item) => item.trim()).filter(Boolean)
    const payload = {
      title: form.get('title'),
      description: form.get('description'),
      required_degree: form.get('required_degree') || null,
      min_experience_years: Number(form.get('min_experience_years') || 0),
      required_skills: splitList(form.get('required_skills') || ''),
      preferred_skills: splitList(form.get('preferred_skills') || ''),
      languages: splitList(form.get('languages') || ''),
      location: form.get('location') || null,
      employment_type: form.get('employment_type') || null,
    }
    setBusy(true)
    try {
      await request(`/admin/jobs/${job.id}`, { method: 'PATCH', token, body: JSON.stringify(payload) })
      setEditing(false)
      onSaved()
    } catch (error) {
      onError(error)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className={`job-edit ${editing ? 'editing' : ''}`}>
      <button className="button button-outline button-small" type="button" onClick={() => setEditing(!editing)}>{editing ? 'Annuler' : 'Modifier'}</button>
      {editing && (
        <form className="job-edit-form form-stack" onSubmit={submit}>
          <div className="form-grid">
            <TextField label="Intitulé" name="title" defaultValue={job.title} required />
            <TextField label="Diplôme demandé" name="required_degree" defaultValue={job.required_degree || ''} />
            <TextField label="Expérience minimum" name="min_experience_years" type="number" min="0" step="0.5" defaultValue={job.min_experience_years || 0} />
            <TextField label="Ville" name="location" defaultValue={job.location || ''} />
            <TextField label="Type de contrat" name="employment_type" defaultValue={job.employment_type || ''} />
            <TextField label="Langues" name="languages" defaultValue={(job.languages || []).join(', ')} />
          </div>
          <label className="field"><span>Description</span><textarea name="description" rows="4" defaultValue={job.description || ''} /></label>
          <label className="field"><span>Compétences obligatoires</span><input name="required_skills" defaultValue={(job.required_skills || []).join(', ')} /></label>
          <label className="field"><span>Compétences souhaitées</span><input name="preferred_skills" defaultValue={(job.preferred_skills || []).join(', ')} /></label>
          <button className="button button-primary button-small" disabled={busy}>{busy ? 'Enregistrement…' : 'Enregistrer les modifications'}</button>
        </form>
      )}
    </div>
  )
}

function ResultDetails({ result, status, error }) {
  if (status !== 'completed' || !result) {
    return <div className="empty-state"><StatusBadge status={status} /><p>{error || 'Le rapport n’est pas encore disponible.'}</p></div>
  }
  const matching = result.matching_result || {}
  const report = result.final_report || {}
  const verification = result.verification_result || {}
  const score = matching.global_score ?? report.global_score
  const scores = matching.criteria_scores || report.criteria_scores || {}
  const criterionLabels = {
    required_skills: 'Compétences obligatoires',
    experience: 'Expérience',
    degree: 'Diplôme',
    preferred_skills: 'Compétences souhaitées',
    languages: 'Langues',
    documents: 'Conformité des documents',
  }
  return (
    <div className="result-content">
      <div className="result-score-block">
        <div className="score-circle" style={{ '--score': `${Number(score) || 0}%` }}><strong>{Number(score || 0).toFixed(0)}<small>%</small></strong></div>
        <div><span className="eyebrow">SCORE DE CORRESPONDANCE</span><h3>{report.assessment || 'Analyse terminée'}</h3><p>{report.conclusion || matching.explanation}</p></div>
      </div>
      <div className="score-breakdown">
        {Object.entries(criterionLabels).map(([key, label]) => (
          <div className="score-line" key={key}><span>{label}</span><div className="score-track"><i style={{ width: `${Math.min(100, Math.max(0, Number(scores[key]) || 0))}%` }} /></div><strong>{Number(scores[key] || 0).toFixed(0)}%</strong></div>
        ))}
      </div>
      <div className="result-columns">
        <div className="result-list good"><span className="eyebrow">POINTS FORTS</span><ul>{(report.strengths || matching.matched_skills || []).map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</ul></div>
        <div className="result-list needs-work"><span className="eyebrow">POINTS À VÉRIFIER</span><ul>{(report.improvement_points || matching.missing_skills || []).map((item, index) => <li key={`${item}-${index}`}>{item}</li>)}</ul></div>
      </div>
      {verification.inconsistencies?.length > 0 && <div className="result-warning"><strong>Vérification documentaire requise</strong><ul>{verification.inconsistencies.map((item, index) => <li key={index}>{typeof item === 'string' ? item : JSON.stringify(item)}</li>)}</ul></div>}
      {report.document_verification && <p className="muted-note">Vérification documentaire : {report.document_verification.status === 'reviewed' ? 'documents examinés' : 'vérification détaillée réservée au recruteur'}.</p>}
      <p className="disclaimer">{report.disclaimer || 'Cette analyse constitue une aide à la décision et ne remplace pas l’évaluation humaine.'}</p>
    </div>
  )
}

function PageIntro({ eyebrow, title, description }) {
  return <div className="page-intro"><span className="eyebrow">{eyebrow}</span><h1>{title}</h1><p>{description}</p></div>
}

function StatCard({ label, value, icon }) {
  return <div className="stat-card"><span className="stat-icon">{icon}</span><strong>{value.toString().padStart(2, '0')}</strong><span>{label}</span></div>
}

function StatusBadge({ status }) {
  const labels = { pending: 'En attente', processing: 'En cours', completed: 'Terminée', failed: 'Échec', submitted: 'Envoyée' }
  return <span className={`status-badge status-${status || 'pending'}`}><i />{labels[status] || status || 'Inconnu'}</span>
}

function TextField({ label, name, type = 'text', ...props }) {
  return <label className="field"><span>{label}</span><input name={name} type={type} {...props} /></label>
}

function FileField({ label, name, required = false, accept, currentFile }) {
  const [selectedFilename, setSelectedFilename] = useState('')
  const fileHint = accept?.includes('image') ? 'PDF ou image' : 'PDF uniquement'
  return (
    <label className="field file-field">
      <span>{label}{required && <b> *</b>}</span>
      <span className="file-control">
        <input
          name={name}
          type="file"
          accept={accept}
          required={required && !currentFile}
          onChange={(event) => setSelectedFilename(event.target.files?.[0]?.name || '')}
        />
        <span className={`file-name ${selectedFilename ? 'file-selected' : ''}`}>{selectedFilename || currentFile || fileHint}</span>
      </span>
    </label>
  )
}

function UploadProgress({ progress, label }) {
  const hasProgress = typeof progress === 'number'
  return (
    <div className="upload-progress" role="status" aria-live="polite">
      <div className="upload-progress-heading">
        <span className="upload-spinner" aria-hidden="true" />
        <span>{progress === 100 ? 'Fichier transmis, validation en cours…' : label}</span>
        {hasProgress && <strong>{progress}%</strong>}
      </div>
      <div
        className="upload-progress-track"
        role="progressbar"
        aria-label="Progression de l’envoi"
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow={hasProgress ? progress : undefined}
      >
        <span
          className={hasProgress ? '' : 'indeterminate'}
          style={hasProgress ? { width: `${progress}%` } : undefined}
        />
      </div>
      <p>Ne fermez pas cette fenêtre pendant l’envoi.</p>
    </div>
  )
}

function DownloadButton({ token, path, filename, label }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function download() {
    setBusy(true)
    setError('')
    try {
      const response = await fetch(`${API_URL}${path}`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      if (!response.ok) {
        const body = await response.json().catch(() => ({}))
        throw new Error(body.detail || `Erreur HTTP ${response.status}`)
      }
      const url = window.URL.createObjectURL(await response.blob())
      const link = document.createElement('a')
      link.href = url
      link.download = filename
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } catch (downloadError) {
      setError(getErrorMessage(downloadError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <span className="download-control">
      <button className="button button-outline button-small" type="button" disabled={busy} onClick={download}>{busy ? 'Téléchargement…' : label}</button>
      {error && <span className="download-error" role="alert">{error}</span>}
    </span>
  )
}

function ApplicationDocuments({ applicationId, token }) {
  const [documents, setDocuments] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    request(`/admin/applications/${applicationId}/documents`, { token })
      .then((response) => setDocuments(response.documents))
      .catch((requestError) => setError(getErrorMessage(requestError)))
      .finally(() => setLoading(false))
  }, [applicationId, token])

  if (error) return <p className="notice notice-error">{error}</p>
  if (loading) return <p className="muted-note">Chargement des documents…</p>
  if (!documents.length) return <p className="muted-note">Aucun document disponible.</p>
  return documents.map((document) => (
    <DownloadButton
      key={document.type}
      token={token}
      path={`/admin/applications/${applicationId}/documents/${document.type}`}
      filename={document.filename}
      label={`Télécharger ${document.label}`}
    />
  ))
}

function Modal({ title, onClose, children, wide = false, closeDisabled = false }) {
  return (
    <div className="modal-overlay" onMouseDown={(event) => { if (!closeDisabled && event.target === event.currentTarget) onClose() }}>
      <section className={`modal ${wide ? 'modal-wide' : ''}`} role="dialog" aria-modal="true" aria-label={title}>
        <div className="modal-heading"><div><span className="eyebrow">TALENTBRIDGE</span><h2 tabIndex={-1} autoFocus>{title}</h2></div><button className="modal-close" aria-label="Fermer" disabled={closeDisabled} onClick={onClose}>×</button></div>
        {children}
      </section>
    </div>
  )
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' })
}

export default App
