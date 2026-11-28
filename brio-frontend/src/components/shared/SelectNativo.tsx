"use client"

import {
  Children,
  isValidElement,
  useEffect,
  useRef,
  useState,
  type OptionHTMLAttributes,
  type ReactNode,
} from "react"
import { Check, ChevronDown } from "lucide-react"

interface SelectNativoProps {
  id?: string
  value: string
  onChange: (valor: string) => void
  children: ReactNode
  disabled?: boolean
  className?: string
  placeholder?: string
}

export function SelectNativo({
  value,
  onChange,
  children,
  disabled = false,
  className = "",
  placeholder = "Selecione...",
}: SelectNativoProps) {
  const [aberto, setAberto] = useState(false)
  const containerRef = useRef<HTMLDivElement>(null)

  const opcoes = Children.toArray(children).flatMap((child) => {
    if (isValidElement<OptionHTMLAttributes<HTMLOptionElement>>(child) && child.type === "option") {
      return [
        {
          value: String(child.props.value ?? ""),
          label: child.props.children,
          disabled: Boolean(child.props.disabled),
        },
      ]
    }
    return []
  })

  const opcaoSelecionada = opcoes.find((op) => op.value === value)

  useEffect(() => {
    function fecharAoClicarFora(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setAberto(false)
      }
    }
    document.addEventListener("mousedown", fecharAoClicarFora)
    return () => document.removeEventListener("mousedown", fecharAoClicarFora)
  }, [])

  return (
    <div ref={containerRef} className="relative w-full">
      <button
        type="button"
        disabled={disabled}
        onClick={() => setAberto((prev) => !prev)}
        className={`flex h-11 w-full items-center justify-between rounded-lg border border-input bg-background px-3 text-left text-base shadow-xs transition-all hover:bg-accent/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 sm:h-9 md:text-sm dark:bg-input/30 ${className}`}
      >
        <span className={opcaoSelecionada ? "truncate text-foreground" : "truncate text-muted-foreground"}>
          {opcaoSelecionada ? opcaoSelecionada.label : placeholder}
        </span>
        <ChevronDown
          aria-hidden
          className={`ml-2 size-4 shrink-0 text-muted-foreground transition-transform duration-200 ${
            aberto ? "rotate-180" : ""
          }`}
        />
      </button>

      {aberto && (
        <div
          role="listbox"
          className="absolute left-0 z-50 mt-1.5 max-h-60 w-full overflow-auto rounded-xl border border-border bg-popover p-1 text-popover-foreground shadow-lg animate-in fade-in-0 zoom-in-95"
        >
          {opcoes.map((opcao) => {
            const selecionado = opcao.value === value
            return (
              <button
                key={opcao.value}
                type="button"
                role="option"
                aria-selected={selecionado}
                disabled={opcao.disabled}
                onClick={() => {
                  onChange(opcao.value)
                  setAberto(false)
                }}
                className={`flex w-full cursor-pointer items-center justify-between rounded-lg px-2.5 py-2 text-left text-sm transition-colors disabled:pointer-events-none disabled:opacity-40 ${
                  selecionado
                    ? "bg-accent font-medium text-accent-foreground"
                    : "hover:bg-accent/60"
                }`}
              >
                <span className="truncate">{opcao.label}</span>
                {selecionado && <Check className="ml-2 size-4 shrink-0 text-primary" />}
              </button>
            )
          })}
        </div>
      )}
    </div>
  )
}