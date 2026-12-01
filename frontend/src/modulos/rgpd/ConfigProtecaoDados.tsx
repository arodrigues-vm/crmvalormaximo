import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { ErroApi } from '../../api/cliente'
import { CampoAreaTexto, CampoTexto } from '../../componentes/campos'
import { dataPt } from '../../componentes/formatar'
import { rgpdApi, type Regra } from './api'

const texto = (e: unknown) => (e instanceof ErroApi ? Object.values(e.campos).flat().join(' ') || e.message : null)

function EditarRegra({ r }: { r: Regra }) {
  const qc = useQueryClient()
  const [v, setV] = useState({
    prazo: r.prazo_meses ? String(r.prazo_meses) : '',
    base: r.base_legal,
    fonte: r.fonte_validacao,
  })
  const gravar = useMutation({
    mutationFn: (ativa?: boolean) =>
      rgpdApi.gravarRegra(r.id, {
        prazo_meses: v.prazo ? Number(v.prazo) : null,
        base_legal: v.base,
        fonte_validacao: v.fonte,
        ...(ativa === undefined ? {} : { ativa }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['rgpd'] }),
  })
  return (
    <details className="caminho">
      <summary>
        <strong>{r.nome}</strong> —{' '}
        {r.ativa
          ? `ativa: ${r.prazo_meses} meses (validada por ${r.validada_por_nome ?? '—'}${r.validada_em ? ` em ${dataPt(r.validada_em.slice(0, 10))}` : ''})`
          : 'sem prazo validado'}
      </summary>
      <p className="ajuda">{r.descricao}</p>
      <div className="grelha-campos">
        <CampoTexto
          rotulo="Prazo (meses)"
          inputMode="numeric"
          value={v.prazo}
          onChange={(e) => setV({ ...v, prazo: e.target.value })}
        />
        <CampoTexto
          rotulo="Validado por / fonte"
          value={v.fonte}
          onChange={(e) => setV({ ...v, fonte: e.target.value })}
        />
        <CampoAreaTexto rotulo="Base legal" value={v.base} onChange={(e) => setV({ ...v, base: e.target.value })} />
      </div>
      {texto(gravar.error) && <p className="erro">{texto(gravar.error)}</p>}
      <div className="barra-gravar">
        <button type="button" className="botao-secundario" onClick={() => gravar.mutate(undefined)}>
          Guardar
        </button>
        {r.ativa ? (
          <button type="button" className="botao-secundario" onClick={() => gravar.mutate(false)}>
            Desativar
          </button>
        ) : (
          <button type="button" className="botao-principal" onClick={() => gravar.mutate(true)}>
            Guardar e ativar
          </button>
        )}
      </div>
    </details>
  )
}

/** F5-05: regras de conservação (sem prazos inventados) e relatório do que passou o prazo (sem apagar nada). */
export function ConfigProtecaoDados() {
  const regras = useQuery({ queryKey: ['rgpd', 'regras'], queryFn: rgpdApi.regras })
  const relatorio = useQuery({ queryKey: ['rgpd', 'relatorio'], queryFn: rgpdApi.relatorio })
  return (
    <section className="bloco configuracao-lista">
      <div className="bloco-conteudo">
        <h2 className="ficha-titulo">Proteção de dados (RGPD)</h2>
        <p className="ajuda">
          Prazos de conservação por tipo de dados. Começam vazios: os prazos legais têm de ser indicados e validados por
          quem tem competência (jurista, contabilista). Uma regra só se ativa com o prazo, a base legal e quem a
          validou. O CRM <strong>nunca apaga nada sozinho</strong>: o relatório abaixo mostra o que passou o prazo, para
          decidir caso a caso.
        </p>
        {(regras.data ?? []).map((r) => (
          <EditarRegra key={r.id} r={r} />
        ))}
        <h3>O que passou o prazo</h3>
        <table className="tabela tabela-compacta">
          <thead>
            <tr>
              <th>Tipo de dados</th>
              <th>Prazo</th>
              <th>Registos</th>
              <th>Exemplos</th>
            </tr>
          </thead>
          <tbody>
            {(relatorio.data ?? []).map((l) => (
              <tr key={l.chave}>
                <td>{l.nome}</td>
                <td>{l.ativa && l.prazo_meses ? `${l.prazo_meses} meses` : 'sem regra ativa'}</td>
                <td>{l.total ?? '—'}</td>
                <td className="ajuda">{l.exemplos.join(', ')}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="ajuda">
          Pedidos das pessoas (cópia dos dados, anonimização): na ficha da entidade, bloco «Direitos da pessoa (RGPD)». A
          anonimização liga-se em Parâmetros, depois de validada.
        </p>
      </div>
    </section>
  )
}
