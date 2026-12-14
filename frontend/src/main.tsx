import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'

// Django sets the csrftoken cookie on this call; apiFetch reads it for every unsafe request.
await fetch('/api/csrf', { credentials: 'same-origin' }).catch(() => {})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
