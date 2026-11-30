import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Fragment } from 'react'

import { useListaFiltrada } from '../../componentes/useListaFiltrada'
import { periodoRapido } from '../painel/api'
import { erroTexto, estatisticasApi, type LinhaFunil } from './api'

const pct = (v: string | null) => (v === null ? '—' : `${v.replace('.', ',')} %`)
const dias = (v: string | null) => (v === null ? '—' : `${v.replace('.', ',')} dias`)

function Indicador({ nome, valor, nota, aviso }: { nome: string; valor: string; nota?: string; aviso?: boolean }) {
  return (
    <div className="indicador">
      <span className="indicador-nome">{nome}</span>
      <strong className="indicador-valor">
        {aviso && <span aria-label="Abaixo do mínimo">⚠ </span>}
        {valor}
      </strong>
      {nota && <span className="indicador-nota">{nota}</span>}
    </div>
  )
}

/** Fase E (D-60): estatísticas da angariação, calculadas no servidor e limitadas ao que cada pessoa pode ver. */
export function EstatisticasAngariacao() {
  const { params, mudar, consulta } = useListaFiltrada()
  const omissao = periodoRapido('ano')
  const filtro = { inicio: omissao.inicio, fim: omissao.fim, ...consulta }
  const { data, error } = useQuery({
    queryKey: ['angariacao', 'estatisticas', filtro],
    queryFn: () => estatisticasApi(filtro),
    placeholderData: keepPreviousData,
  })
  const seletor = (campo: string, rotulo: string, todos: string, opcoes: { id: number; nome: string }[]) =>
    opcoes.length > (campo === 'responsavel' ? 1 : 0) && (
      <select aria-label={rotulo} value={params.get(campo) ?? ''} onChange={(e) => mudar({ [campo]: e.target.value })}>
        <option value="">{todos}</option>
        {opcoes.map((o) => (
          <option key={o.id} value={o.id}>
            {o.nome}
          </option>
        ))}
      </select>
    )
  const t: LinhaFunil | undefined = data?.total
  const m = data?.minimos
  return (
    <div className="estatisticas">
      <div className="barra-lista">
        <label>
          De <input type="date" value={filtro.inicio} onChange={(e) => mudar({ inicio: e.target.value })} />
        </label>
        <label>
          a <input type="date" value={filtro.fim} onChange={(e) => mudar({ fim: e.target.value })} />
        </label>
        <div className="botoes-periodo" role="group" aria-label="Período rápido">
          {(
            [
              ['mes', 'Este mês'],
              ['ano', 'Este ano'],
              ['12meses', 'Últimos 12 meses'],
            ] as const
          ).map(([v, n]) => (
            <button key={v} type="button" onClick={() => mudar(periodoRapido(v))}>
              {n}
            </button>
          ))}
        </div>
        {data && seletor('equipa', 'Equipa', 'Todas as equipas', data.filtros.equipas)}
        {data && seletor('responsavel', 'Consultor', 'Todos os consultores', data.filtros.pessoas)}
        {data && seletor('origem', 'Origem', 'Todas as origens', data.filtros.origens)}
        {data && seletor('zona', 'Zona', 'Todas as zonas', data.filtros.zonas)}
      </div>
      {erroTexto(error) && <p className="erro">{erroTexto(error)}</p>}
      {t && m && (
        <>
          <section className="quadro-painel">
            <h2>Funil de angariação</h2>
            <div className="indicadores">
              <Indicador nome="Contactos" valor={String(t.contactos)} nota="Registados no «Contactar»" />
              <Indicador nome="Reuniões marcadas" valor={String(t.reunioes_marcadas)} />
              <Indicador
                nome="Contacto → reunião"
                valor={pct(t.racio_reuniao)}
                nota={`Mínimo ${m.racio_reuniao} %`}
                aviso={t.aviso_reuniao}
              />
              <Indicador
                nome="Reuniões realizadas"
                valor={String(t.reunioes_realizadas)}
                nota="Com resultado registado"
              />
              <Indicador
                nome="Acordos"
                valor={String(t.acordos)}
                nota={`${t.acordos_exclusivo} exclusivo · ${t.acordos_nao_exclusivo} não exclusivo`}
              />
              <Indicador
                nome="Reunião → acordo"
                valor={pct(t.racio_acordo)}
                nota={`Mínimo ${m.racio_acordo} %`}
                aviso={t.aviso_acordo}
              />
              <Indicador
                nome="Dias até à venda (média)"
                valor={dias(t.dias_ate_venda)}
                nota={`Início do CMI → proposta aceite · ${t.vendas_com_dias} venda(s)`}
              />
              <Indicador
                nome="Exclusivos residenciais em carteira"
                valor={String(t.carteira_exclusivos)}
                nota={`Hoje · meta ${m.meta_exclusivos} por consultor`}
              />
            </div>
            {(t.aviso_reuniao || t.aviso_acordo) && (
              <p className="aviso">
                ⚠ Há rácios abaixo do mínimo. Reveja os guiões e as objeções mais ouvidas (quadros abaixo).
              </p>
            )}
            <p className="ajuda">
              Contactos e reuniões contam pela data no período; a carteira é a de hoje. O filtro «Origem» só se aplica
              aos contactos e às reuniões.
            </p>
          </section>

          <section className="quadro-painel">
            <h2>Por consultor</h2>
            <div className="tabela-rolar">
              <table className="tabela tabela-compacta">
                <thead>
                  <tr>
                    <th>Consultor</th>
                    <th>Contactos</th>
                    <th>Reuniões marcadas</th>
                    <th>Contacto → reunião</th>
                    <th>Reuniões realizadas</th>
                    <th>Acordos</th>
                    <th>Reunião → acordo</th>
                    <th>Dias até à venda</th>
                    <th>Exclusivos / meta</th>
                  </tr>
                </thead>
                <tbody>
                  {data.consultores.map((c) => (
                    <tr key={c.id}>
                      <td>{c.nome}</td>
                      <td>{c.contactos}</td>
                      <td>{c.reunioes_marcadas}</td>
                      <td>
                        {c.aviso_reuniao && '⚠ '}
                        {pct(c.racio_reuniao)}
                      </td>
                      <td>{c.reunioes_realizadas}</td>
                      <td>{c.acordos}</td>
                      <td>
                        {c.aviso_acordo && '⚠ '}
                        {pct(c.racio_acordo)}
                      </td>
                      <td>{dias(c.dias_ate_venda)}</td>
                      <td>
                        {c.carteira_exclusivos} / {m.meta_exclusivos}
                      </td>
                    </tr>
                  ))}
                  {data.consultores.length === 0 && (
                    <tr>
                      <td colSpan={9}>Sem registos no período.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>

          <div className="grelha-painel">
            <section className="quadro-painel">
              <h2>Objeções mais ouvidas</h2>
              <table className="tabela tabela-compacta">
                <thead>
                  <tr>
                    <th>Objeção</th>
                    <th>Vezes</th>
                    <th>Reuniões com ela que deram acordo</th>
                  </tr>
                </thead>
                <tbody>
                  {data.objecoes.map((o) => (
                    <tr key={o.id}>
                      <td>{o.objecao}</td>
                      <td>{o.ouvida}</td>
                      <td>{o.reunioes ? `${pct(o.pct_acordo)} (${o.acordos} de ${o.reunioes})` : '—'}</td>
                    </tr>
                  ))}
                  {data.objecoes.length === 0 && (
                    <tr>
                      <td colSpan={3}>Sem objeções registadas no período.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </section>
            <section className="quadro-painel">
              <h2>Guiões mais usados</h2>
              <table className="tabela tabela-compacta">
                <thead>
                  <tr>
                    <th>Guião (versão)</th>
                    <th>Usos</th>
                    <th>Reunião marcada</th>
                  </tr>
                </thead>
                <tbody>
                  {data.guioes.map((g) => (
                    <Fragment key={g.id}>
                      <tr>
                        <td>
                          <strong>{g.titulo}</strong>
                        </td>
                        <td>{g.usos}</td>
                        <td>{pct(g.taxa)}</td>
                      </tr>
                      {g.versoes.length > 1 &&
                        g.versoes.map((x) => (
                          <tr key={`${g.id}-${x.versao}`}>
                            <td className="ajuda">↳ versão {x.versao ?? '?'}</td>
                            <td>{x.usos}</td>
                            <td>{pct(x.taxa)}</td>
                          </tr>
                        ))}
                    </Fragment>
                  ))}
                  {data.guioes.length === 0 && (
                    <tr>
                      <td colSpan={3}>Sem contactos com guião no período.</td>
                    </tr>
                  )}
                </tbody>
              </table>
              <p className="ajuda">
                Quando um guião é alterado, cada versão aparece numa linha: compare a taxa antes e depois do ajuste.
              </p>
            </section>
          </div>
        </>
      )}
    </div>
  )
}
