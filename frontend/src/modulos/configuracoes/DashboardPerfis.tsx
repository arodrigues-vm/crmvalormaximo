import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'

import { EditorPainel } from '../painel/EditorPainel'
import { useEditorPainel } from '../painel/estadoEditor'
import { painelApi, type DisposicaoPerfil } from '../painel/api'

const PERFIS = [
  { valor: 'consultor', nome: 'Consultor' },
  { valor: 'responsavel', nome: 'Responsável de Equipa' },
  { valor: 'assistente', nome: 'Assistente' },
  { valor: 'administrador', nome: 'Administrador' },
]

/** Configurações → Dashboard por perfil: a disposição de partida de cada perfil (só o Administrador). */
export function DashboardPerfis() {
  const [perfil, setPerfil] = useState('consultor')
  const { data, isLoading } = useQuery({
    queryKey: ['painel', 'perfil', perfil],
    queryFn: () => painelApi.perfil(perfil),
  })
  return (
    <section className="bloco configuracao-lista">
      <div className="bloco-conteudo">
        <h2 className="ficha-titulo">Dashboard por perfil</h2>
        <p className="ajuda">
          Escolha a disposição com que cada perfil começa: quadros ligados, nomes, largura, altura, cores de fundo,
          ordem e contadores. Cada pessoa pode depois ajustá-la à sua maneira em «Personalizar» e voltar a esta com
          «Repor o inicial». Cada pessoa só vê os quadros e os números a que tem acesso.
        </p>
        <label className="campo">
          <span>Perfil</span>
          <select value={perfil} onChange={(e) => setPerfil(e.target.value)}>
            {PERFIS.map((p) => (
              <option key={p.valor} value={p.valor}>
                {p.nome}
              </option>
            ))}
          </select>
        </label>
        {isLoading || !data ? <p className="a-carregar">A carregar…</p> : <Formulario key={perfil} d={data} />}
      </div>
    </section>
  )
}

function Formulario({ d }: { d: DisposicaoPerfil }) {
  const qc = useQueryClient()
  const editor = useEditorPainel(d)
  const [aviso, setAviso] = useState('')
  const [aplicarATodos, setAplicarATodos] = useState(false)
  const [erro, setErro] = useState('')
  const depois = (texto: string) => (r: DisposicaoPerfil) => {
    qc.setQueryData(['painel', 'perfil', d.perfil], r)
    editor.reiniciar(r)
    setAplicarATodos(false)
    qc.invalidateQueries({ queryKey: ['painel', 'disposicao'] })
    setErro('')
    setAviso(texto)
  }
  const falhou = (e: Error) => {
    setAviso('')
    setErro(e.message)
  }
  const gravar = useMutation({
    mutationFn: () => painelApi.guardarPerfil(d.perfil, { ...editor.escolha(), aplicar_a_todos: aplicarATodos }),
    onSuccess: depois(`Dashboard de partida do perfil ${d.nome_perfil} gravado.`),
    onError: falhou,
  })
  const repor = useMutation({
    mutationFn: () => painelApi.reporPerfil(d.perfil),
    onSuccess: depois('Reposto o Dashboard de origem para este perfil.'),
    onError: falhou,
  })
  return (
    <>
      <p className="ajuda">
        {d.personalizado ? 'Este perfil tem uma disposição definida.' : 'Este perfil usa a disposição de origem.'}
      </p>
      <EditorPainel d={d} editor={editor} />
      {d.pessoais > 0 && (
        <div className="aviso-pessoais">
          <p>
            {d.pessoais === 1
              ? '1 pessoa com este perfil tem um Dashboard pessoal'
              : `${d.pessoais} pessoas com este perfil têm um Dashboard pessoal`}{' '}
            (personalizado ou arrumado por elas) e não veem esta disposição.
          </p>
          <label className="caixa">
            <input type="checkbox" checked={aplicarATodos} onChange={(e) => setAplicarATodos(e.target.checked)} />
            Aplicar também a quem já personalizou (as escolhas pessoais ficam guardadas no histórico)
          </label>
        </div>
      )}
      <div className="ficha-acoes">
        <button
          type="button"
          className="botao-principal"
          disabled={gravar.isPending}
          onClick={() => {
            if (
              !aplicarATodos ||
              window.confirm(
                `Substituir o Dashboard pessoal de ${d.pessoais === 1 ? '1 pessoa' : `${d.pessoais} pessoas`} pelo do perfil?`,
              )
            )
              gravar.mutate()
          }}
        >
          Gravar
        </button>
        {d.personalizado && (
          <button
            type="button"
            className="botao-secundario"
            disabled={repor.isPending}
            onClick={() => {
              if (window.confirm(`Repor o Dashboard de origem para o perfil ${d.nome_perfil}?`)) repor.mutate()
            }}
          >
            Repor de origem
          </button>
        )}
      </div>
      {aviso && <p role="status">{aviso}</p>}
      {erro && (
        <p role="alert" className="erro">
          {erro}
        </p>
      )}
    </>
  )
}
