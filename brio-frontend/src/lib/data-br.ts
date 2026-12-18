// Dentro do sistema a data é sempre "aaaa-mm-dd" (padrão ISO). Só a TELA usa dd/mm/aaaa.
// Nunca use new Date("aaaa-mm-dd") para exibir: o JavaScript lê como meia-noite em UTC,
// e no Brasil isso mostra o dia anterior.

export function isoParaBR(iso: string): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso)
  return m ? `${m[3]}/${m[2]}/${m[1]}` : ""
}

export function brParaISO(texto: string): string | null {
  const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(texto)
  if (!m) return null

  const dia = Number(m[1])
  const mes = Number(m[2])
  const ano = Number(m[3])
  if (ano < 1900 || ano > 2100) return null

  // Confere se a data existe de verdade (31/02 não existe)
  const data = new Date(ano, mes - 1, dia)
  const existe =
    data.getFullYear() === ano && data.getMonth() === mes - 1 && data.getDate() === dia
  return existe ? `${m[3]}-${m[2]}-${m[1]}` : null
}

export function aplicarMascaraData(bruto: string): string {
  const digitos = bruto.replace(/\D/g, "").slice(0, 8)
  if (digitos.length <= 2) return digitos
  if (digitos.length <= 4) return `${digitos.slice(0, 2)}/${digitos.slice(2)}`
  return `${digitos.slice(0, 2)}/${digitos.slice(2, 4)}/${digitos.slice(4)}`
}