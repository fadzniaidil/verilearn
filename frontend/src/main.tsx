import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// index.css is the whole design system — see its header for the direction.
// The Material Dashboard bootstrap sheet it replaced lived outside frontend/,
// which broke container builds and blocked its own image assets in dev.
import './index.css'
import './workspace.css'
import App from './App.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
