/** Small, consistent wayfinding icons. Labels remain the accessible names. */
export function NavigationIcon({ page }: { page: string }) {
  const paths: Record<string, string> = {
    dashboard: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
    student: 'M6 3h9l4 4v14H6z M14 3v5h5 M9 12h7 M9 16h5',
    supervisor: 'M9 4h6v4H9z M9 6H5v15h14V6h-4 M9 13l2 2 4-4',
    examiner: 'M10 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14 M15 15l6 6',
    research_papers: 'M12 5C9 3 5 3 2 4v15c3-1 7-1 10 1 3-2 7-2 10-1V4c-3-1-7-1-10 1z M12 5v15',
    admin: 'M4 7h16 M4 17h16 M8 4v6 M16 14v6',
    programme_coordinator: 'M5 20V10 M12 20V4 M19 20v-7',
    menu_management: 'M8 5h13 M8 12h13 M8 19h13 M3 5h1 M3 12h1 M3 19h1',
  }
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[page] ?? (page.includes('research') ? paths.research_papers : paths.student)} /></svg>
}
