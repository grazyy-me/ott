import { useState } from 'react'
import { X } from 'lucide-react'

/** Small notice in the demo build: sample catalog, no server, nothing is charged */
export function DemoBadge() {
  const [open, setOpen] = useState(true)
  if (!open) return null
  return (
    <div
      role='note'
      className='fixed bottom-3 left-3 z-[100] flex max-w-[calc(100vw-1.5rem)] items-center gap-2 rounded-full border border-white/15 bg-black/75 py-1.5 ps-3.5 pe-1.5 text-xs text-white/85 shadow-lg backdrop-blur'
    >
      <span className='size-1.5 shrink-0 rounded-full bg-amber-400' />
      <span>
        <b className='font-semibold text-white'>Demo</b> · sample titles · sign in
        with any email · nothing is charged
      </span>
      <button
        type='button'
        onClick={() => setOpen(false)}
        aria-label='Hide demo notice'
        className='rounded-full p-1 hover:bg-white/15'
      >
        <X className='size-3.5' />
      </button>
    </div>
  )
}
