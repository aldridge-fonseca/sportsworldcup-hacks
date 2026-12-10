/**
 * LandingFooter — minimal monochrome footer: copyright left, technology
 * name-checks right.
 */
const SPONSORS = ['Lyzr', 'Qdrant', 'Enkrypt AI']

export default function LandingFooter() {
  return (
    <footer className="flex flex-col items-center justify-between gap-3 border-t border-pitch-700 bg-pitch-950 px-8 py-8 text-sm text-ink-muted sm:flex-row md:px-28">
      <span>© 2026 The 26 · Post-hackathon project</span>
      <span className="flex items-center gap-2">
        {SPONSORS.map((name, i) => (
          <span key={name} className="flex items-center gap-2">
            {i > 0 && <span className="text-white/25">·</span>}
            <a href="#" className="transition hover:text-white">
              {name}
            </a>
          </span>
        ))}
      </span>
    </footer>
  )
}
