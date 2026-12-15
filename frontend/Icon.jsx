import React from 'react'
const paths={
  Investigate:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6',
  Notifications:'M5 10a7 7 0 0 1 14 0v5l2 3H3l2-3zM10 21h4',
  'Access & audit':'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3',
  Overview:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  'Security events':'M3 5h18M3 12h5l2-4 4 8 2-4h5M3 19h18',
  Timeline:'M3 6h5m4 0h9M3 12h11m4 0h3M3 18h3m4 0h11M8 4h4v4H8zM14 10h4v4h-4zM6 16h4v4H6z',
  Incidents:'M12 2l8 3v6q0 7-8 11-8-4-8-11V5zM12 7v5m0 4h.01',
  Copilot:'M11 3Q10 12 2 13q8 1 9 9 1-8 9-9-8-1-9-10M19 2v6m-3-3h6',
  'System health':'M2 12h5l3-9 4 18 3-9h5',
  panel:'M3 4h18v16H3zM9 4v16',menu:'M3 6h18M3 12h18M3 18h18',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1 1m12 12 1 1M5 19l1-1M18 6l1-1',
  moon:'M21 14A9 9 0 0 1 10 3a9 9 0 1 0 11 11Z',
  exit:'M10 4H4v16h6m-1-8h12m-4-4 4 4-4 4',
  alerts:'M5 10a7 7 0 0 1 14 0q0 4 2 7H3q2-3 2-7M10 20q2 3 4 0',
  critical:'M12 3 2 20h20zM12 9v4m0 3h.01',
  refresh:'M20 10a8 8 0 1 0-2 8M20 4v6h-6',
  arrow:'M4 12h16m-6-6 6 6-6 6',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
  close:'M6 6l12 12M18 6 6 18'
}
export default function Icon({name,size=19}){
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]}/></svg>
}
