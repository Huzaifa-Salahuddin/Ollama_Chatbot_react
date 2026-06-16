import { useRef } from 'react'
import { ArrowUp } from 'lucide-react'

export default function ComposerInput({ value, onChange, onSend, disabled }) {
  const textareaRef = useRef(null)

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      if (!disabled && value.trim()) onSend()
    }
  }

  const handleChange = (e) => {
    onChange(e.target.value)
    const el = textareaRef.current
    if (el) {
      el.style.height = 'auto'
      el.style.height = `${Math.min(el.scrollHeight, 160)}px`
    }
  }

  return (
    <div className="flex items-end gap-2 rounded-2xl border border-hairline bg-white px-3 py-2 shadow-soft">
      <textarea
        ref={textareaRef}
        rows={1}
        value={value}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        placeholder="Ask something about the indexed documents..."
        disabled={disabled}
        className="flex-1 resize-none bg-transparent py-1.5 text-[15px] text-ink placeholder:text-muted/70 focus:outline-none disabled:opacity-60"
      />
      <button
        onClick={onSend}
        disabled={disabled || !value.trim()}
        className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent text-white transition disabled:bg-hairline disabled:text-muted"
      >
        <ArrowUp size={16} />
      </button>
    </div>
  )
}
