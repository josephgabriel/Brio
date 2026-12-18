import { useEffect, useRef, useState } from "react"
import { CalendarDays } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { aplicarMascaraData, brParaISO, isoParaBR } from "@/lib/data-br"

interface CampoDataProps {
  id: string
  /** Data no formato aaaa-mm-dd, ou "" quando vazia */
  value: string
  onChange: (iso: string) => void
  min?: string
  max?: string
  required?: boolean
  disabled?: boolean
}

export function CampoData({ id, value, onChange, min, max, required, disabled }: CampoDataProps) {
  const [texto, setTexto] = useState(() => isoParaBR(value))
  const [tocou, setTocou] = useState(false)
  const campoRef = useRef<HTMLInputElement>(null)
  const seletorRef = useRef<HTMLInputElement>(null)

  // O valor mudou por fora (por exemplo, a prova acabou de carregar da API)? Atualiza o texto.
  // Enquanto a pessoa digita, "texto" e "value" concordam, então nada é sobrescrito.
  useEffect(() => {
    if (value !== (brParaISO(texto) ?? "")) setTexto(isoParaBR(value))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value])

  const iso = brParaISO(texto)
  let erro: string | null = null
  if (texto.length > 0) {
    if (iso === null) erro = "Digite uma data válida, como 25/12/2026."
    else if ((min && iso < min) || (max && iso > max)) erro = "Data fora do período permitido."
  }

  // Impede salvar o formulário com uma data pela metade ou inexistente: sem isso, o campo
  // viraria "vazio" em silêncio e a prova seria salva sem data.
  useEffect(() => {
    campoRef.current?.setCustomValidity(erro ?? "")
  }, [erro])

  const mostrarErro = erro !== null && (texto.length === 10 || tocou)

  function aoDigitar(bruto: string) {
    const novo = aplicarMascaraData(bruto)
    setTexto(novo)
    onChange(brParaISO(novo) ?? "")
  }

  function abrirCalendario() {
    const seletor = seletorRef.current
    if (!seletor) return
    try {
      seletor.showPicker()
    } catch {
      seletor.focus()
    }
  }

  return (
    <div>
      <div className="relative">
        <Input
          ref={campoRef}
          id={id}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          placeholder="dd/mm/aaaa"
          maxLength={10}
          value={texto}
          onChange={(e) => aoDigitar(e.target.value)}
          onBlur={() => setTocou(true)}
          required={required}
          disabled={disabled}
          aria-invalid={mostrarErro}
          aria-describedby={mostrarErro ? `${id}-erro` : undefined}
          className="pr-11 text-base md:text-sm"
        />

        <Button
          type="button"
          variant="ghost"
          size="icon"
          className="absolute right-1 top-1/2 size-8 -translate-y-1/2"
          aria-label="Abrir calendário"
          title="Abrir calendário"
          onClick={abrirCalendario}
          disabled={disabled}
        >
          <CalendarDays className="size-4" />
        </Button>

        {/* O seletor nativo existe só para o calendário aparecer: fica invisível e fora do Tab */}
        <input
          ref={seletorRef}
          type="date"
          tabIndex={-1}
          aria-hidden
          value={value}
          min={min}
          max={max}
          onChange={(e) => {
            setTexto(isoParaBR(e.target.value))
            onChange(e.target.value)
          }}
          className="pointer-events-none absolute bottom-0 right-0 size-0 opacity-0"
        />
      </div>

      {mostrarErro && (
        <p id={`${id}-erro`} className="mt-1.5 text-xs text-destructive">
          {erro}
        </p>
      )}
    </div>
  )
}