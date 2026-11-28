import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState, type FormEvent, type ReactNode } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { BlocosConfiguraveis } from '../../componentes/BlocosConfiguraveis'
import { CampoAreaTexto, CampoSelecao, CampoTexto, Dado } from '../../componentes/campos'
import { CabecalhoRegisto } from '../../componentes/Ficha'
import { comoRegistoCp, usePersonalizados } from '../../componentes/personalizados'
import { SeletorPesquisavel, type OpcaoPesquisa } from '../../componentes/SeletorPesquisavel'
import { useGuardaSaida } from '../../componentes/useGuardaSaida'
import { entidadesApi } from '../entidades/api'
import { enviosApi, type Envio } from './api'
import { AvisoModo } from './Consumo'
import { ECRA_ENVIO } from './disposicao'

interface Valores {
  tipo: 'individual' | 'campanha'
  entidade: OpcaoPesquisa | null
  plano: string
  remetente: string
  assunto: string
  corpo: string
}

export function EnvioNovo() {
  const [p] = useSearchParams()
  const entidade = p.get('entidade')
  const { data } = useQuery({
    queryKey: ['entidades', entidade],
    queryFn: () => entidadesApi.obter(entidade!),
    enabled: !!entidade,
  })
  if (entidade && !data) return <p className="a-carregar">A carregar…</p>
  return (
    <Formulario
      inicial={{
        tipo: p.get('tipo') === 'campanha' ? 'campanha' : 'individual',
        entidade: data ? { id: data.id, titulo: data.nome_completo } : null,
        plano: p.get('plano') ?? '',
        remetente: '',
        assunto: '',
        corpo: 'Olá {nome},\n\n',
      }}
    />
  )
}

export function EnvioEditar() {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({ queryKey: ['envios-email', id], queryFn: () => enviosApi.obter(id) })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data) return <p className="aviso">Envio não encontrado ou sem acesso.</p>
  if (!data.acoes.editar || data.estado !== 'preparado')
    return <p className="aviso">Este envio já não pode ser alterado.</p>
  return (
    <Formulario
      key={data.versao}
      envio={data}
      inicial={{
        tipo: data.tipo,
        entidade: data.entidade ? { id: data.entidade, titulo: data.entidade_nome ?? '' } : null,
        plano: data.plano ? String(data.plano) : '',
        remetente: String(data.remetente),
        assunto: data.assunto,
        corpo: data.corpo,
      }}
    />
  )
}

function Formulario({ envio, inicial }: { envio?: Envio; inicial: Valores }) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const base0 = useMemo(() => inicial, [inicial])
  const [v, setV] = useState(base0)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const [aGravar, setAGravar] = useState(false)
  const cp = usePersonalizados(ECRA_ENVIO, comoRegistoCp(envio))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(base0) || cp.alterado)
  const opcoes = useQuery({ queryKey: ['envios-email', 'opcoes'], queryFn: enviosApi.opcoes })
  const mudar = <K extends keyof Valores>(k: K, x: Valores[K]) => setV((a) => ({ ...a, [k]: x }))
  const remetentes = opcoes.data?.remetentes ?? []
  const planoEscolhido = opcoes.data?.planos.find((p) => String(p.id) === v.plano)

  async function submeter(e: FormEvent) {
    e.preventDefault()
    setAGravar(true)
    setErros({})
    setErroGeral(null)
    const corpo = {
      remetente: v.remetente ? Number(v.remetente) : null,
      assunto: v.assunto,
      corpo: v.corpo,
      campos_personalizados: cp.paraApi(),
    }
    try {
      const r = envio
        ? await enviosApi.atualizar(envio.id, { ...corpo, versao: envio.versao })
        : await enviosApi.criar({
            ...corpo,
            tipo: v.tipo,
            entidade: v.tipo === 'individual' ? (v.entidade?.id ?? null) : null,
            plano: v.tipo === 'campanha' && v.plano ? Number(v.plano) : null,
          })
      guarda.libertar()
      qc.invalidateQueries({ queryKey: ['envios-email'] })
      qc.setQueryData(['envios-email', String(r.id)], r)
      navegar(`/comunicacao/${r.id}`, { replace: !envio })
    } catch (err) {
      if (err instanceof ErroApi && err.estado === 400) {
        setErros(err.campos as Record<string, string[]>)
        setErroGeral('Corrija os campos assinalados.')
      } else setErroGeral(err instanceof ErroApi ? err.message : 'Não foi possível gravar.')
    } finally {
      setAGravar(false)
    }
  }

  function campo(k: string): ReactNode {
    switch (k) {
      case 'tipo':
        return envio ? (
          <Dado rotulo="Tipo">{envio.tipo_nome}</Dado>
        ) : (
          <CampoSelecao
            rotulo="Tipo"
            value={v.tipo}
            onChange={(e) => mudar('tipo', e.target.value as Valores['tipo'])}
            opcoes={[
              { valor: 'individual', nome: 'Email a uma entidade' },
              ...(opcoes.data?.planos.length ? [{ valor: 'campanha', nome: 'Campanha (plano de marketing)' }] : []),
            ]}
          />
        )
      case 'entidade':
        if (v.tipo !== 'individual') return null
        return envio ? (
          <Dado rotulo="Entidade">{envio.entidade_nome}</Dado>
        ) : (
          <SeletorPesquisavel
            rotulo="Entidade"
            chave="entidades"
            procurar={entidadesApi.procurar}
            valor={v.entidade}
            aoMudar={(x) => mudar('entidade', x)}
            erro={erros.entidade?.join(' ')}
          />
        )
      case 'plano':
        if (v.tipo !== 'campanha') return null
        return envio ? (
          <Dado rotulo="Plano de Marketing de Entidades">{envio.plano_nome}</Dado>
        ) : (
          <CampoSelecao
            rotulo="Plano de Marketing de Entidades"
            vazio="— escolha —"
            value={v.plano}
            onChange={(e) => mudar('plano', e.target.value)}
            opcoes={(opcoes.data?.planos ?? []).map((p) => ({ valor: p.id, nome: p.nome }))}
            erro={erros.plano}
            ajuda={`Recebem as entidades ativas no plano, com a regra de RGPD do plano${
              planoEscolhido ? ` (${planoEscolhido.fundamento})` : ''
            }.`}
          />
        )
      case 'remetente':
        return (
          <CampoSelecao
            rotulo="Remetente"
            required
            vazio={remetentes.length ? '— escolha —' : 'Sem remetentes autorizados'}
            value={v.remetente}
            onChange={(e) => mudar('remetente', e.target.value)}
            opcoes={remetentes.map((r) => ({ valor: r.id, nome: r.nome }))}
            erro={erros.remetente}
            ajuda={remetentes.length ? undefined : 'Peça ao Administrador um remetente (Configurações → Emails).'}
          />
        )
      case 'assunto':
        return (
          <CampoTexto
            rotulo="Assunto"
            required
            largo
            maxLength={200}
            value={v.assunto}
            onChange={(e) => mudar('assunto', e.target.value)}
            erro={erros.assunto}
          />
        )
      case 'corpo':
        return (
          <CampoAreaTexto
            rotulo="Mensagem"
            rows={10}
            value={v.corpo}
            onChange={(e) => mudar('corpo', e.target.value)}
            erro={erros.corpo}
            ajuda="Texto simples. {nome} é trocado pelo nome de cada destinatário."
          />
        )
    }
    return null
  }

  return (
    <form className="ficha ficha-edicao" onSubmit={submeter} noValidate>
      <CabecalhoRegisto
        modulo="Comunicação"
        caminho="/comunicacao"
        referencia={envio?.referencia ?? 'Novo'}
        titulo={envio ? 'Alterar email' : v.tipo === 'campanha' ? 'Nova campanha' : 'Novo email'}
      />
      {opcoes.data && <AvisoModo modo={opcoes.data.modo} />}
      <p className="ajuda">
        Guardar só prepara o email: ainda não envia. Na página seguinte vê os destinatários e confirma o envio.
      </p>
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral}
        </p>
      )}
      <BlocosConfiguraveis def={ECRA_ENVIO} modo="editar" personalizados={cp} campo={campo} erros={erros} />
      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() => navegar(envio ? `/comunicacao/${envio.id}` : '/comunicacao')}
        >
          Cancelar
        </button>
        <button type="submit" className="botao-principal" disabled={aGravar}>
          {aGravar ? 'A preparar…' : 'Preparar'}
        </button>
      </div>
      {guarda.dialogo}
    </form>
  )
}
