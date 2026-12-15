import { useQuery } from '@tanstack/react-query'

import { pedido } from '../api/cliente'
import { localVazio, type Local } from './local'
import { RotuloCtx, useRotulo } from './rotulo'

interface Item {
  id: number
  nome: string
}

interface Props {
  valor: Local
  aoMudar: (l: Local) => void
  erro?: string[] | string
}

/**
 * Distrito/Região Autónoma → Concelho → Freguesia (CAOP), com listas suspensas dependentes (D-83).
 * Para registar basta o distrito e o concelho; a freguesia é opcional.
 */
export function SeletorLocalizacao(props: Props) {
  // O nome alterado (D-44) aplica-se ao título; os seletores Distrito/Concelho/Freguesia mantêm os seus.
  const titulo = useRotulo('Localização administrativa')
  return (
    <RotuloCtx.Provider value={null}>
      <Seletor {...props} titulo={titulo} />
    </RotuloCtx.Provider>
  )
}

function Seletor({ valor, aoMudar, erro, titulo }: Props & { titulo: string }) {
  const { distrito, concelho, freguesia } = valor
  const distritos = useQuery({
    queryKey: ['loc', 'distritos'],
    queryFn: () => pedido<Item[]>('/api/localizacao/distritos/'),
    staleTime: Infinity,
  })
  const concelhos = useQuery({
    queryKey: ['loc', 'concelhos', distrito],
    queryFn: () => pedido<Item[]>(`/api/localizacao/concelhos/?distrito=${distrito}`),
    enabled: distrito !== null,
    staleTime: Infinity,
  })
  const freguesias = useQuery({
    queryKey: ['loc', 'freguesias', concelho],
    queryFn: () => pedido<Item[]>(`/api/localizacao/freguesias/?concelho=${concelho}`),
    enabled: concelho !== null,
    staleTime: Infinity,
  })

  if (distritos.data && distritos.data.length === 0) {
    return (
      <p className="ajuda largo">
        O catálogo oficial de localizações (CAOP) ainda não foi carregado. Preencha a localidade e o código postal.
      </p>
    )
  }

  const num = (s: string) => (s ? Number(s) : null)
  const mensagem = Array.isArray(erro) ? erro.join(' ') : erro

  return (
    <div className="localizacao largo" role="group" aria-labelledby="loc-titulo">
      <span id="loc-titulo" className="rotulo-falso localizacao-titulo">
        {titulo}
      </span>
      <div className="campo">
        <label htmlFor="loc-distrito">Distrito / Região Autónoma</label>
        <select
          id="loc-distrito"
          value={distrito ?? ''}
          onChange={(e) => aoMudar({ ...localVazio, distrito: num(e.target.value) })}
        >
          <option value="">—</option>
          {distritos.data?.map((d) => (
            <option key={d.id} value={d.id}>
              {d.nome}
            </option>
          ))}
        </select>
      </div>
      <div className="campo">
        <label htmlFor="loc-concelho">Concelho</label>
        <select
          id="loc-concelho"
          value={concelho ?? ''}
          disabled={distrito === null}
          onChange={(e) => aoMudar({ distrito, concelho: num(e.target.value), freguesia: null })}
        >
          <option value="">—</option>
          {concelhos.data?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.nome}
            </option>
          ))}
        </select>
      </div>
      <div className="campo">
        <label htmlFor="loc-freguesia">Freguesia (opcional)</label>
        <select
          id="loc-freguesia"
          value={freguesia ?? ''}
          disabled={concelho === null}
          onChange={(e) => aoMudar({ distrito, concelho, freguesia: num(e.target.value) })}
        >
          <option value="">—</option>
          {freguesias.data?.map((f) => (
            <option key={f.id} value={f.id}>
              {f.nome}
            </option>
          ))}
        </select>
      </div>
      {mensagem && (
        <span className="erro localizacao-titulo" role="alert">
          {mensagem}
        </span>
      )}
    </div>
  )
}
