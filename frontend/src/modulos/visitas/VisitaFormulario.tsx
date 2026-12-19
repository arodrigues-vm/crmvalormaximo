import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useMemo, useState, type FormEvent, type ReactNode } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { BlocosConfiguraveis, Largo } from '../../componentes/BlocosConfiguraveis'
import { CampoAreaTexto, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { CabecalhoRegisto } from '../../componentes/Ficha'
import { dataPt } from '../../componentes/formatar'
import { CampoResponsavelVisita } from '../../componentes/ResponsaveisVisita'
import { categoriaDe, opcoesOrigem, useResponsaveisDasFichas } from '../../componentes/responsaveisVisita'
import { SeletorPesquisavel, type OpcaoPesquisa } from '../../componentes/SeletorPesquisavel'
import { comoRegistoCp, usePersonalizados } from '../../componentes/personalizados'
import { useGuardaSaida } from '../../componentes/useGuardaSaida'
import { entidadesApi } from '../entidades/api'
import { imoveisApi, procurarImoveis } from '../imoveis/api'
import { hora, visitasApi, type Visita } from './api'
import { CRITERIOS_VISITA, ECRA_VISITA } from './disposicao'

interface Valores {
  entidade: OpcaoPesquisa | null
  imovel: OpcaoPesquisa | null
  imovelRegistado: boolean
  imovel_descricao: string
  imovel_localizacao: string
  imovel_origem: string
  cliente_origem: string
  cliente_nome: string
  agente_comprador: OpcaoPesquisa | null
  agente_imovel: OpcaoPesquisa | null
  acompanhantes: OpcaoPesquisa[]
  data: string
  hora_entrada: string
  hora_saida: string
  estado: string
  avaliacao: Record<string, string>
  mais_gostou: string
  menos_gostou: string
  compraria: string
  mantem_interesse: string
  observacoes: string
}

const t = (v: number | null | undefined) => (v === null || v === undefined ? '' : String(v))
const id = (v: string) => (v ? Number(v) : null)

export function VisitaNova() {
  const [params] = useSearchParams()
  const imovelId = params.get('imovel')
  const entidadeId = params.get('entidade')
  const imovel = useQuery({
    queryKey: ['imoveis', imovelId],
    queryFn: () => imoveisApi.obter(imovelId!),
    enabled: !!imovelId,
  })
  const entidade = useQuery({
    queryKey: ['entidades', entidadeId],
    queryFn: () => entidadesApi.obter(entidadeId!),
    enabled: !!entidadeId,
  })
  if ((imovelId && imovel.isLoading) || (entidadeId && entidade.isLoading))
    return <p className="a-carregar">A carregar…</p>
  const i = imovel.data
  const e = entidade.data
  return (
    <Formulario
      imovelInicial={i ? { id: i.id, titulo: i.referencia, detalhe: i.localidade } : null}
      entidadeInicial={e ? { id: e.id, titulo: e.nome_completo, detalhe: e.referencia } : null}
    />
  )
}

export function VisitaEditar() {
  const { id: pk = '' } = useParams()
  const { data, isLoading } = useQuery({ queryKey: ['visitas', pk], queryFn: () => visitasApi.obter(pk) })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data) return <p className="aviso">Visita não encontrada ou sem acesso.</p>
  if (!data.acoes.editar) return <p className="aviso">Não tem permissão para editar esta visita.</p>
  return <Formulario visita={data} key={data.versao} />
}

function Formulario({
  visita,
  imovelInicial = null,
  entidadeInicial = null,
}: {
  visita?: Visita
  imovelInicial?: OpcaoPesquisa | null
  entidadeInicial?: OpcaoPesquisa | null
}) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const opcoes = useQuery({ queryKey: ['visitas', 'opcoes'], queryFn: visitasApi.opcoes, staleTime: 60_000 })
  const o = opcoes.data
  const inicial = useMemo<Valores>(
    () => ({
      entidade: visita
        ? visita.entidade
          ? { id: visita.entidade, titulo: visita.entidade_nome ?? 'Entidade a que não tem acesso' }
          : null
        : entidadeInicial,
      imovel: visita?.imovel ? { id: visita.imovel, titulo: visita.imovel_descricao } : visita ? null : imovelInicial,
      imovelRegistado: visita ? visita.imovel !== null : true,
      imovel_descricao: visita?.imovel_descricao_livre ?? '',
      imovel_localizacao: visita?.imovel_localizacao ?? '',
      imovel_origem: t(visita?.imovel_origem),
      cliente_origem: t(visita?.cliente_origem),
      cliente_nome: visita?.cliente_nome ?? '',
      agente_comprador: visita?.agente_comprador
        ? { id: visita.agente_comprador, titulo: visita.agente_comprador_nome ?? '' }
        : null,
      agente_imovel: visita?.agente_imovel
        ? { id: visita.agente_imovel, titulo: visita.agente_imovel_nome ?? '' }
        : null,
      acompanhantes: visita?.acompanhantes_detalhe.map((a) => ({ id: a.id, titulo: a.nome })) ?? [],
      data: visita?.data ?? '',
      hora_entrada: hora(visita?.hora_entrada ?? null) ?? '',
      hora_saida: hora(visita?.hora_saida ?? null) ?? '',
      estado: t(visita?.estado),
      avaliacao: Object.fromEntries(
        Object.keys(visita ?? {})
          .filter((k) => k.startsWith('av_'))
          .map((k) => [k, t(visita![k as `av_${string}`])]),
      ),
      mais_gostou: visita?.mais_gostou ?? '',
      menos_gostou: visita?.menos_gostou ?? '',
      compraria: t(visita?.compraria),
      mantem_interesse: t(visita?.mantem_interesse),
      observacoes: visita?.observacoes ?? '',
    }),
    [visita, imovelInicial, entidadeInicial],
  )
  const [v, setV] = useState(inicial)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const [aGravar, setAGravar] = useState(false)
  const [novoAcompanhante, setNovoAcompanhante] = useState<OpcaoPesquisa | null>(null)
  // D-77: de onde é o imóvel (não registado) e o cliente (com imóvel registado; por omissão, da Equipa).
  const catImovel = v.imovelRegistado ? undefined : categoriaDe(o?.origens, v.imovel_origem)
  const catCliente = v.imovelRegistado ? (categoriaDe(o?.origens, v.cliente_origem) ?? 'equipa') : 'equipa'
  const realizada = o?.estados.find((e) => String(e.id) === v.estado)?.categoria === 'realizada'
  // D-89: proposta aceite do imóvel escolhido (aviso ao marcar uma visita depois da aceitação).
  const imovelEscolhido = v.imovelRegistado ? (v.imovel?.id ?? null) : null
  const propostaAceite = useQuery({
    queryKey: ['visitas', 'proposta-aceite', imovelEscolhido],
    queryFn: () => visitasApi.propostaAceite(imovelEscolhido!),
    enabled: !!imovelEscolhido,
  })
  const clienteFora = catCliente !== 'equipa'
  const fichas = useResponsaveisDasFichas(
    v.imovelRegistado ? (v.imovel?.id ?? null) : null,
    clienteFora ? null : (v.entidade?.id ?? null),
  )
  const cp = usePersonalizados(ECRA_VISITA, comoRegistoCp(visita))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(inicial) || cp.alterado)
  const mudar = <K extends keyof Valores>(c: K, x: Valores[K]) => setV((a) => ({ ...a, [c]: x }))
  const lista = (x?: { id: number; nome: string }[]) => (x ?? []).map((i) => ({ valor: i.id, nome: i.nome }))
  const criterios = o?.criterios ?? []

  async function submeter(e: FormEvent) {
    e.preventDefault()
    setAGravar(true)
    setErros({})
    setErroGeral(null)
    const corpo = {
      entidade: clienteFora ? null : (v.entidade?.id ?? null),
      imovel: v.imovelRegistado ? (v.imovel?.id ?? null) : null,
      imovel_descricao_livre: v.imovelRegistado ? '' : v.imovel_descricao,
      imovel_localizacao: v.imovelRegistado ? '' : v.imovel_localizacao,
      imovel_origem: v.imovelRegistado ? null : id(v.imovel_origem),
      cliente_origem: v.imovelRegistado ? id(v.cliente_origem) : null,
      cliente_nome: clienteFora ? v.cliente_nome : '',
      agente_comprador: clienteFora ? (v.agente_comprador?.id ?? null) : null,
      agente_imovel: v.imovelRegistado ? null : (v.agente_imovel?.id ?? null),
      acompanhantes: v.acompanhantes.map((a) => a.id),
      data: v.data || null,
      hora_entrada: v.hora_entrada || null,
      hora_saida: v.hora_saida || null,
      estado: id(v.estado),
      ...Object.fromEntries(criterios.map((c) => [c.campo, id(v.avaliacao[c.campo] ?? '')])),
      mais_gostou: v.mais_gostou,
      menos_gostou: v.menos_gostou,
      compraria: id(v.compraria),
      mantem_interesse: realizada ? id(v.mantem_interesse) : null,
      observacoes: v.observacoes,
    }
    try {
      const r = visita
        ? await visitasApi.atualizar(visita.id, {
            ...corpo,
            campos_personalizados: cp.paraApi(),
            versao: visita.versao,
          })
        : await visitasApi.criar({ ...corpo, campos_personalizados: cp.paraApi() })
      guarda.libertar()
      qc.invalidateQueries({ queryKey: ['visitas'] })
      qc.invalidateQueries({ queryKey: ['interesses'] })
      qc.setQueryData(['visitas', String(r.id)], r)
      navegar(`/visitas/${r.id}`, { replace: !visita })
    } catch (err) {
      if (err instanceof ErroApi && err.estado === 400) {
        setErros(err.campos)
        setErroGeral('Corrija os campos assinalados.')
      } else setErroGeral(err instanceof ErroApi ? err.message : 'Não foi possível gravar.')
    } finally {
      setAGravar(false)
    }
  }

  function desenharCampo(c: string): ReactNode {
    if (c in CRITERIOS_VISITA)
      return (
        <CampoSelecao
          rotulo={criterios.find((x) => x.campo === c)?.nome ?? CRITERIOS_VISITA[c]}
          vazio="—"
          value={v.avaliacao[c] ?? ''}
          onChange={(e) => mudar('avaliacao', { ...v.avaliacao, [c]: e.target.value })}
          opcoes={lista(o?.avaliacoes)}
          erro={erros[c]}
        />
      )
    switch (c) {
      case 'imovel_registado':
        return (
          <CampoSelecao
            rotulo="O imóvel está registado no CRM?"
            value={v.imovelRegistado ? 'sim' : 'nao'}
            onChange={(e) => mudar('imovelRegistado', e.target.value === 'sim')}
            opcoes={[
              { valor: 'sim', nome: 'Sim' },
              { valor: 'nao', nome: 'Não (imóvel de agente externo ou da rede)' },
            ]}
          />
        )
      case 'imovel':
        return v.imovelRegistado ? (
          <SeletorPesquisavel
            rotulo="Imóvel"
            chave="imoveis"
            procurar={procurarImoveis}
            valor={v.imovel}
            aoMudar={(x) => mudar('imovel', x)}
            erro={erros.imovel?.join(' ')}
            placeholder="Ex.: 10 T3 Maia"
          />
        ) : (
          <CampoTexto
            rotulo="Descrição do imóvel"
            value={v.imovel_descricao}
            onChange={(e) => mudar('imovel_descricao', e.target.value)}
            erro={erros.imovel ?? erros.imovel_descricao_livre}
            placeholder="Ex.: Moradia T4 com piscina"
          />
        )
      case 'imovel_localizacao':
        return v.imovelRegistado ? null : (
          <CampoTexto
            rotulo="Localização (breve)"
            value={v.imovel_localizacao}
            onChange={(e) => mudar('imovel_localizacao', e.target.value)}
            erro={erros.imovel_localizacao}
            placeholder="Ex.: junto à praia de Matosinhos"
          />
        )
      case 'imovel_origem':
        return v.imovelRegistado ? null : (
          <CampoSelecao
            rotulo="Angariação"
            vazio="— escolher —"
            value={v.imovel_origem}
            onChange={(e) => setV((a) => ({ ...a, imovel_origem: e.target.value, agente_imovel: null }))}
            opcoes={opcoesOrigem(o?.origens, true)}
            erro={erros.imovel_origem}
          />
        )
      case 'cliente_origem':
        return !v.imovelRegistado ? null : (
          <CampoSelecao
            rotulo="O cliente é"
            vazio="Da Equipa (por omissão)"
            value={v.cliente_origem}
            onChange={(e) => setV((a) => ({ ...a, cliente_origem: e.target.value, agente_comprador: null }))}
            opcoes={opcoesOrigem(o?.origens)}
            erro={erros.cliente_origem}
          />
        )
      case 'entidade':
        return clienteFora ? (
          <CampoTexto
            rotulo="Cliente"
            value={v.cliente_nome}
            onChange={(e) => mudar('cliente_nome', e.target.value)}
            erro={erros.cliente_nome}
            placeholder="Nome do cliente"
            ajuda="Cliente da Rede ou externo: escreva só o nome (não se cria ficha em Entidades)."
          />
        ) : (
          <SeletorPesquisavel
            rotulo="Cliente"
            chave="entidades"
            procurar={entidadesApi.procurar}
            valor={v.entidade}
            aoMudar={(x) => mudar('entidade', x)}
            erro={erros.entidade?.join(' ')}
          />
        )
      case 'agente_comprador':
        return (
          <CampoResponsavelVisita
            rotulo="Responsável pelo cliente"
            escolher={clienteFora}
            categoria={catCliente}
            daFicha={fichas.entidade?.responsavel_nome}
            semFicha={v.entidade ? '…' : 'Escolha primeiro o cliente.'}
            valor={v.agente_comprador}
            aoMudar={(x) => mudar('agente_comprador', x)}
            erro={erros.agente_comprador}
          />
        )
      case 'agente_imovel':
        return (
          <CampoResponsavelVisita
            rotulo="Responsável pelo imóvel"
            escolher={!v.imovelRegistado}
            categoria={catImovel}
            daFicha={fichas.imovel?.responsavel_imovel_nome}
            semFicha={
              !v.imovel
                ? 'Escolha primeiro o imóvel.'
                : fichas.imovel
                  ? 'O imóvel não tem responsável: indique-o na ficha do imóvel.'
                  : '…'
            }
            valor={v.agente_imovel}
            aoMudar={(x) => mudar('agente_imovel', x)}
            erro={erros.agente_imovel}
          />
        )
      case 'estado':
        return (
          <CampoSelecao
            rotulo="Estado"
            vazio={visita ? undefined : 'Por omissão: Agendada'}
            value={v.estado}
            onChange={(e) => mudar('estado', e.target.value)}
            opcoes={lista(o?.estados)}
            erro={erros.estado}
          />
        )
      case 'data': {
        const aceite = propostaAceite.data
        const depois = aceite?.data_aceitacao && v.data && v.data > aceite.data_aceitacao
        return (
          <>
            <CampoTexto
              rotulo="Data da visita"
              type="date"
              required
              value={v.data}
              onChange={(e) => mudar('data', e.target.value)}
              erro={erros.data}
            />
            {depois && (
              <p className="aviso-duplicados largo" role="alert">
                Atenção: este imóvel tem a proposta {aceite.referencia} aceite desde{' '}
                {dataPt(aceite.data_aceitacao ?? null)}. Confirme se a visita ainda faz sentido.
              </p>
            )}
          </>
        )
      }
      case 'hora_entrada':
        return (
          <CampoTexto
            rotulo="Hora de entrada"
            type="time"
            value={v.hora_entrada}
            onChange={(e) => mudar('hora_entrada', e.target.value)}
            erro={erros.hora_entrada}
          />
        )
      case 'hora_saida':
        return (
          <CampoTexto
            rotulo="Hora de saída"
            type="time"
            value={v.hora_saida}
            onChange={(e) => mudar('hora_saida', e.target.value)}
            erro={erros.hora_saida}
          />
        )
      case 'acompanhantes':
        return (
          <Largo>
            <ul className="lista-proprietarios">
              {v.acompanhantes.map((a) => (
                <li key={a.id}>
                  <span className="proprietario-nome">{a.titulo}</span>
                  <button
                    type="button"
                    className="botao-icone"
                    aria-label={`Remover ${a.titulo}`}
                    onClick={() =>
                      mudar(
                        'acompanhantes',
                        v.acompanhantes.filter((x) => x.id !== a.id),
                      )
                    }
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
            <div className="novo-proprietario">
              <SeletorPesquisavel
                rotulo="Acompanhantes (outras pessoas na visita)"
                chave="entidades"
                procurar={entidadesApi.procurar}
                valor={novoAcompanhante}
                aoMudar={(x) => {
                  if (x) {
                    mudar('acompanhantes', [...v.acompanhantes, x])
                    setNovoAcompanhante(null)
                  }
                }}
                excluir={[...v.acompanhantes.map((a) => a.id), ...(v.entidade ? [v.entidade.id] : [])]}
              />
            </div>
          </Largo>
        )
      case 'ajuda_avaliacao':
        return <p className="ajuda largo">Preencha depois da visita, com a opinião do cliente.</p>
      case 'mais_gostou':
        return (
          <CampoAreaTexto
            rotulo="O que mais gostou?"
            value={v.mais_gostou}
            onChange={(e) => mudar('mais_gostou', e.target.value)}
          />
        )
      case 'menos_gostou':
        return (
          <CampoAreaTexto
            rotulo="O que menos gostou?"
            value={v.menos_gostou}
            onChange={(e) => mudar('menos_gostou', e.target.value)}
          />
        )
      case 'mantem_interesse':
        return realizada ? (
          <CampoSelecao
            rotulo="Mantém interesse no imóvel?"
            vazio="—"
            value={v.mantem_interesse}
            onChange={(e) => mudar('mantem_interesse', e.target.value)}
            opcoes={lista(o?.sim_nao)}
            ajuda="Atualiza o Seguimento Compradores: «Não» passa o interesse a «Desistiu»; «Sim» volta a «Ativo»."
            erro={erros.mantem_interesse}
          />
        ) : null
      case 'compraria':
        return (
          <CampoSelecao
            rotulo="Compraria este imóvel?"
            vazio="—"
            value={v.compraria}
            onChange={(e) => mudar('compraria', e.target.value)}
            opcoes={lista(o?.sim_nao)}
            erro={erros.compraria}
          />
        )
      case 'observacoes':
        return (
          <CampoAreaTexto
            rotulo="Observações"
            value={v.observacoes}
            onChange={(e) => mudar('observacoes', e.target.value)}
          />
        )
    }
    return null
  }

  return (
    <form className="ficha ficha-edicao" onSubmit={submeter} noValidate>
      <CabecalhoRegisto
        modulo="Visitas"
        caminho="/visitas"
        referencia={visita?.referencia ?? 'Nova'}
        titulo={visita ? 'Editar visita' : 'Nova visita'}
      />
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral}
        </p>
      )}

      <BlocosConfiguraveis
        def={ECRA_VISITA}
        modo="editar"
        personalizados={cp}
        campo={desenharCampo}
        erros={erros}
        abertoInicial={(b) => (b.chave === 'avaliacao' ? !!visita : b.chave === 'observacoes' ? !!v.observacoes : true)}
      />

      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() => navegar(visita ? `/visitas/${visita.id}` : '/visitas')}
        >
          Cancelar
        </button>
        <button type="submit" className="botao-principal" disabled={aGravar}>
          {aGravar ? 'A guardar…' : 'Guardar'}
        </button>
      </div>
      {guarda.dialogo}
    </form>
  )
}
