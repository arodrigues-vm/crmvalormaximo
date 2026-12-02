import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { estruturaDeOrigem, menuApi, type EstruturaMenu } from '../../app/menu'
import { GRUPOS } from '../../app/modulos'

const NOME_ORIGEM = new Map(GRUPOS.flatMap((g) => g.modulos.map((m) => [m.chave, m.nome] as const)))

/** Junta à estrutura gravada os módulos que ela não refere (ex.: módulos novos), no seu grupo de origem. */
function completar(e: EstruturaMenu): EstruturaMenu {
  const grupos = e.grupos.map((g) => ({ ...g, modulos: g.modulos.filter((c) => NOME_ORIGEM.has(c)) }))
  const colocados = new Set(grupos.flatMap((g) => g.modulos))
  for (const g of GRUPOS)
    for (const m of g.modulos) {
      if (colocados.has(m.chave)) continue
      let alvo = grupos.find((x) => x.nome === g.nome)
      if (!alvo) {
        alvo = { nome: g.nome, modulos: [] }
        grupos.push(alvo)
      }
      alvo.modulos.push(m.chave)
    }
  return { grupos, ocultos: [...e.ocultos], nomes: { ...e.nomes } }
}

function mover<T>(lista: T[], i: number, d: number): T[] {
  const j = i + d
  if (j < 0 || j >= lista.length) return lista
  const n = [...lista]
  ;[n[i], n[j]] = [n[j], n[i]]
  return n
}

/** Configurações → Menu lateral: grupos, ordem, nomes e módulos escondidos (só o Administrador). */
export function MenuLateral() {
  const qc = useQueryClient()
  const { data, isLoading } = useQuery({ queryKey: ['menu-lateral'], queryFn: menuApi.obter })
  const [e, setE] = useState<EstruturaMenu | null>(null)
  const [erro, setErro] = useState('')
  const [aviso, setAviso] = useState('')

  useEffect(() => {
    if (data) setE(completar(data.estrutura ?? estruturaDeOrigem()))
  }, [data])

  const aoTerminar = (r: { estrutura: EstruturaMenu | null }, texto: string) => {
    qc.setQueryData(['menu-lateral'], r)
    setErro('')
    setAviso(texto)
  }
  const aoFalhar = (x: unknown) => {
    setAviso('')
    setErro(x instanceof ErroApi ? x.message : 'Não foi possível gravar.')
  }
  const gravar = useMutation({
    mutationFn: (estrutura: EstruturaMenu) => menuApi.gravar(estrutura),
    onSuccess: (r) => aoTerminar(r, 'Menu gravado.'),
    onError: aoFalhar,
  })
  const repor = useMutation({
    mutationFn: menuApi.repor,
    onSuccess: (r) => aoTerminar(r, 'Menu reposto como de origem.'),
    onError: aoFalhar,
  })

  if (isLoading || !e) return <p className="a-carregar">A carregar…</p>

  const mudarGrupos = (grupos: EstruturaMenu['grupos']) => setE({ ...e, grupos })
  const mudarGrupo = (gi: number, novo: Partial<EstruturaMenu['grupos'][number]>) =>
    mudarGrupos(e.grupos.map((g, i) => (i === gi ? { ...g, ...novo } : g)))
  const moverModulo = (chave: string, destino: number) =>
    mudarGrupos(
      e.grupos.map((g, i) => {
        const sem = g.modulos.filter((c) => c !== chave)
        return i === destino ? { ...g, modulos: [...sem, chave] } : { ...g, modulos: sem }
      }),
    )
  const alternarOculto = (chave: string) =>
    setE({
      ...e,
      ocultos: e.ocultos.includes(chave) ? e.ocultos.filter((c) => c !== chave) : [...e.ocultos, chave],
    })
  const renomear = (chave: string, nome: string) => {
    const nomes = { ...e.nomes }
    if (nome.trim() && nome.trim() !== NOME_ORIGEM.get(chave)) nomes[chave] = nome
    else delete nomes[chave]
    setE({ ...e, nomes })
  }
  const enviar = () => {
    const nomes = Object.fromEntries(Object.entries(e.nomes).map(([c, n]) => [c, n.trim()]))
    gravar.mutate({ ...e, grupos: e.grupos.filter((g) => g.modulos.length > 0), nomes })
  }

  return (
    <section className="bloco configuracao-lista">
      <div className="bloco-conteudo">
        <h2 className="ficha-titulo">Menu lateral</h2>
        <p className="ajuda">
          Mude a ordem e o nome dos grupos, mova cada módulo para outro grupo, dê-lhe outro nome ou esconda-o. Esconder
          um módulo só o tira do menu: as permissões não mudam. As Configurações nunca podem ser escondidas. Grupos
          vazios desaparecem ao gravar.
        </p>
        {e.grupos.map((g, gi) => (
          <fieldset key={gi} className="menu-config-grupo">
            <legend>
              <input
                aria-label={`Nome do grupo ${gi + 1}`}
                value={g.nome}
                maxLength={40}
                onChange={(ev) => mudarGrupo(gi, { nome: ev.target.value })}
              />
              <button
                type="button"
                aria-label={`Subir o grupo ${g.nome}`}
                onClick={() => mudarGrupos(mover(e.grupos, gi, -1))}
              >
                ↑
              </button>
              <button
                type="button"
                aria-label={`Descer o grupo ${g.nome}`}
                onClick={() => mudarGrupos(mover(e.grupos, gi, 1))}
              >
                ↓
              </button>
            </legend>
            {g.modulos.length === 0 && <p className="ajuda">Grupo vazio.</p>}
            <ul className="menu-config-modulos">
              {g.modulos.map((c, mi) => (
                <li key={c} className={e.ocultos.includes(c) ? 'menu-config-oculto' : undefined}>
                  <input
                    aria-label={`Nome no menu de ${NOME_ORIGEM.get(c)}`}
                    value={e.nomes[c] ?? NOME_ORIGEM.get(c) ?? c}
                    maxLength={60}
                    onChange={(ev) => renomear(c, ev.target.value)}
                  />
                  <button
                    type="button"
                    aria-label={`Subir ${NOME_ORIGEM.get(c)}`}
                    onClick={() => mudarGrupo(gi, { modulos: mover(g.modulos, mi, -1) })}
                  >
                    ↑
                  </button>
                  <button
                    type="button"
                    aria-label={`Descer ${NOME_ORIGEM.get(c)}`}
                    onClick={() => mudarGrupo(gi, { modulos: mover(g.modulos, mi, 1) })}
                  >
                    ↓
                  </button>
                  <select
                    aria-label={`Grupo de ${NOME_ORIGEM.get(c)}`}
                    value={gi}
                    onChange={(ev) => moverModulo(c, Number(ev.target.value))}
                  >
                    {e.grupos.map((x, xi) => (
                      <option key={xi} value={xi}>
                        {x.nome || `Grupo ${xi + 1}`}
                      </option>
                    ))}
                  </select>
                  {c !== 'configuracoes' && (
                    <label>
                      <input type="checkbox" checked={e.ocultos.includes(c)} onChange={() => alternarOculto(c)} />{' '}
                      Esconder
                    </label>
                  )}
                </li>
              ))}
            </ul>
          </fieldset>
        ))}
        <div className="ficha-acoes">
          <button
            type="button"
            disabled={e.grupos.length >= 15}
            onClick={() => mudarGrupos([...e.grupos, { nome: 'Novo grupo', modulos: [] }])}
          >
            Novo grupo
          </button>
          <button type="button" className="botao-principal" disabled={gravar.isPending} onClick={enviar}>
            Gravar
          </button>
          <button
            type="button"
            disabled={repor.isPending}
            onClick={() => {
              if (window.confirm('Repor o menu como de origem? A configuração atual perde-se (fica na auditoria).'))
                repor.mutate()
            }}
          >
            Repor de origem
          </button>
        </div>
        {aviso && <p role="status">{aviso}</p>}
        {erro && (
          <p role="alert" className="erro">
            {erro}
          </p>
        )}
      </div>
    </section>
  )
}
