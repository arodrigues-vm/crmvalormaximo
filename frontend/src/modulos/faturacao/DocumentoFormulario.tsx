import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useMemo, useState, type FormEvent, type ReactNode } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'

import { ErroApi } from '../../api/cliente'
import { BlocosConfiguraveis } from '../../componentes/BlocosConfiguraveis'
import { CampoAreaTexto, CampoSelecao, CampoTexto } from '../../componentes/campos'
import { CabecalhoRegisto } from '../../componentes/Ficha'
import { formatarEuros } from '../../componentes/formatar'
import { comoRegistoCp, usePersonalizados } from '../../componentes/personalizados'
import { useGuardaSaida } from '../../componentes/useGuardaSaida'
import { comissoesApi } from '../comissoes/api'
import { documentosApi, type Documento } from './api'
import { ECRA_DOCUMENTO } from './disposicao'

const t = (v: string | number | null | undefined) => (v === null || v === undefined ? '' : String(v))
const n = (v: string | null) => (v === null ? '' : String(Number(v)))
const dec = (v: string) => (v.trim() ? v.trim().replace(/\s/g, '').replace(',', '.') : null)
const centimos = (v: string) => {
  const x = Number(dec(v))
  return dec(v) === null || Number.isNaN(x) ? null : Math.round(x * 100)
}
/** Pré-visualização de base × taxa (em cêntimos inteiros, arredondada ao cêntimo). O servidor faz o cálculo que
 *  conta: só se envia o valor quando o utilizador o escreve (documento com outro valor). */
function calculado(base: string, taxa: string): string {
  const b = centimos(base)
  const tx = centimos(taxa)
  if (b === null || tx === null) return ''
  return (Math.round((b * tx) / 10000) / 100).toFixed(2).replace('.', ',')
}
const euro = (c: number) => (c / 100).toFixed(2).replace('.', ',')
/** Valor gravado só conta como «escrito à mão» se for diferente do que a taxa daria. */
const manual = (valor: string | null, base: string, taxa: string | null) => {
  const v = n(valor)
  return v && centimos(v) !== centimos(calculado(base, n(taxa))) ? v : ''
}

export function DocumentoNovo() {
  const [p] = useSearchParams()
  const comissao = p.get('comissao')
  if (!comissao)
    return <p className="aviso">Os documentos registam-se a partir da comissão (Pagamentos aos consultores).</p>
  return (
    <Formulario
      comissaoId={Number(comissao)}
      inicial={{
        consultor: p.get('consultor') ?? '',
        prestacao: p.get('prestacao') ?? '',
        tipo: '',
        documento_original: '',
        serie: '',
        numero: '',
        data_emissao: '',
        base: p.get('valor') ?? '',
        taxa_iva: '',
        iva: '',
        taxa_retencao: '',
        retencao: '',
        taxa_seguranca_social: '',
        seguranca_social: '',
        observacoes: '',
      }}
    />
  )
}

export function DocumentoEditar() {
  const { id = '' } = useParams()
  const { data, isLoading } = useQuery({
    queryKey: ['documentos-consultor', id],
    queryFn: () => documentosApi.obter(id),
  })
  if (isLoading) return <p className="a-carregar">A carregar…</p>
  if (!data) return <p className="aviso">Documento não encontrado ou sem acesso.</p>
  if (!data.acoes.editar) return <p className="aviso">Não tem permissão para editar este documento.</p>
  return (
    <Formulario
      key={data.versao}
      documento={data}
      comissaoId={data.comissao}
      inicial={{
        consultor: String(data.consultor),
        prestacao: t(data.prestacao),
        tipo: String(data.tipo),
        documento_original: t(data.documento_original),
        serie: data.serie,
        numero: data.numero,
        data_emissao: data.data_emissao,
        base: n(data.base),
        taxa_iva: n(data.taxa_iva),
        iva: manual(data.iva, n(data.base), data.taxa_iva),
        taxa_retencao: n(data.taxa_retencao),
        retencao: manual(data.retencao, n(data.base), data.taxa_retencao),
        taxa_seguranca_social: n(data.taxa_seguranca_social),
        seguranca_social: manual(data.seguranca_social, n(data.base), data.taxa_seguranca_social),
        observacoes: data.observacoes,
      }}
    />
  )
}

type Valores = Record<
  | 'consultor'
  | 'prestacao'
  | 'tipo'
  | 'documento_original'
  | 'serie'
  | 'numero'
  | 'data_emissao'
  | 'base'
  | 'taxa_iva'
  | 'iva'
  | 'taxa_retencao'
  | 'retencao'
  | 'taxa_seguranca_social'
  | 'seguranca_social'
  | 'observacoes',
  string
>

function Formulario({
  documento,
  comissaoId,
  inicial,
}: {
  documento?: Documento
  comissaoId: number
  inicial: Valores
}) {
  const navegar = useNavigate()
  const qc = useQueryClient()
  const base0 = useMemo(() => inicial, [inicial])
  const [v, setV] = useState(base0)
  const [erros, setErros] = useState<Record<string, string[]>>({})
  const [erroGeral, setErroGeral] = useState<string | null>(null)
  const [aGravar, setAGravar] = useState(false)
  const cp = usePersonalizados(ECRA_DOCUMENTO, comoRegistoCp(documento))
  const guarda = useGuardaSaida(JSON.stringify(v) !== JSON.stringify(base0) || cp.alterado)
  const opcoes = useQuery({
    queryKey: ['documentos-consultor', 'opcoes'],
    queryFn: documentosApi.opcoes,
    staleTime: 60_000,
  })
  const comissao = useQuery({
    queryKey: ['comissoes', String(comissaoId)],
    queryFn: () => comissoesApi.obter(comissaoId),
  })
  const outros = useQuery({
    queryKey: ['documentos-consultor', 'lista', { comissao: comissaoId, consultor: v.consultor }],
    queryFn: () => documentosApi.listar({ comissao: String(comissaoId), consultor: v.consultor }),
    enabled: !!v.consultor,
  })
  // IVA, retenção na fonte e Segurança Social: o campo mostra o valor calculado pela taxa; se o utilizador o
  // escrever, fica esse (até mudar a base ou a taxa, que voltam ao calculado).
  const mudar = (k: keyof Valores, x: string) =>
    setV((a) => ({
      ...a,
      [k]: x,
      ...(k === 'base' || k === 'taxa_iva' ? { iva: '' } : {}),
      ...(k === 'base' || k === 'taxa_retencao' ? { retencao: '' } : {}),
      ...(k === 'base' || k === 'taxa_seguranca_social' ? { seguranca_social: '' } : {}),
    }))
  const c = comissao.data
  const consultores = [
    ...new Map((c?.beneficiarios ?? []).map((b) => [b.utilizador, b.utilizador_nome ?? ''])).entries(),
  ]
  const prestacoes = (c?.prestacoes ?? []).filter((p) => String(p.utilizador) === v.consultor)
  const credito = opcoes.data?.tipos.find((x) => String(x.id) === v.tipo)?.categoria === 'credito'
  const comPagamentos = !!documento?.movimentos.length
  const mostrar = (valor: string, taxa: string) => valor || calculado(v.base, taxa) || (taxa ? '' : '0,00')
  const ivaVisto = mostrar(v.iva, v.taxa_iva)
  const totalVisto = centimos(v.base) !== null ? euro(centimos(v.base)! + (centimos(ivaVisto) ?? 0)) : ''
  /** D-91: base (sem IVA) proposta — o valor da prestação ou o que falta faturar a este consultor (do servidor). */
  const baseSugerida = (consultor: string, prestacao: string): string | null => {
    const p = c?.prestacoes.find((x) => String(x.id) === prestacao)
    if (p) return n(p.valor)
    const r = c?.pagamentos_consultores.find((x) => String(x.utilizador) === consultor)
    return r?.base_por_faturar ? n(r.base_por_faturar) : null
  }
  const [baseTocada, setBaseTocada] = useState(!!documento || !!base0.base)
  useEffect(() => {
    // Documento novo: preenche a base quando a comissão chega (pode ser alterada).
    if (baseTocada || !c) return
    const s = baseSugerida(v.consultor, v.prestacao)
    if (s !== null) setV((a) => ({ ...a, base: s, retencao: '', iva: '', seguranca_social: '' }))
    setBaseTocada(true)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [c, baseTocada])
  const escolher = (consultor: string, prestacao: string, extra: Partial<Valores> = {}) =>
    setV((a) => {
      const s = documento ? null : baseSugerida(consultor, prestacao)
      const novos = s !== null ? { base: s, iva: '', retencao: '', seguranca_social: '' } : {}
      return { ...a, ...extra, consultor, prestacao, ...novos }
    })

  async function submeter(e: FormEvent) {
    e.preventDefault()
    setAGravar(true)
    setErros({})
    setErroGeral(null)
    const corpo: Record<string, unknown> = {
      comissao: comissaoId,
      consultor: v.consultor ? Number(v.consultor) : null,
      prestacao: v.prestacao ? Number(v.prestacao) : null,
      tipo: v.tipo ? Number(v.tipo) : null,
      documento_original: credito && v.documento_original ? Number(v.documento_original) : null,
      serie: v.serie.trim(),
      numero: v.numero.trim(),
      data_emissao: v.data_emissao || null,
      base: dec(v.base),
      taxa_iva: dec(v.taxa_iva),
      taxa_retencao: dec(v.taxa_retencao),
      taxa_seguranca_social: dec(v.taxa_seguranca_social),
      observacoes: v.observacoes,
      campos_personalizados: cp.paraApi(),
    }
    // IVA vazio = o servidor calcula-o a partir da base e da taxa.
    if (v.iva.trim()) corpo.iva = dec(v.iva)
    // Retenção vazia = o servidor calcula-a pela taxa sobre a base (sem IVA); sem taxa fica 0.
    if (v.retencao.trim()) corpo.retencao = dec(v.retencao)
    if (v.seguranca_social.trim()) corpo.seguranca_social = dec(v.seguranca_social)
    if (comPagamentos) {
      for (const k of [
        'comissao',
        'consultor',
        'tipo',
        'base',
        'taxa_iva',
        'iva',
        'taxa_retencao',
        'retencao',
        'taxa_seguranca_social',
        'seguranca_social',
        'documento_original',
      ])
        delete corpo[k]
    }
    try {
      const r = documento
        ? await documentosApi.atualizar(documento.id, { ...corpo, versao: documento.versao })
        : await documentosApi.criar(corpo)
      guarda.libertar()
      qc.invalidateQueries({ queryKey: ['documentos-consultor'] })
      qc.invalidateQueries({ queryKey: ['comissoes'] })
      qc.setQueryData(['documentos-consultor', String(r.id)], r)
      navegar(`/faturacao/documentos/${r.id}`, { replace: !documento })
    } catch (err) {
      if (err instanceof ErroApi && err.estado === 400) {
        setErros(err.campos as Record<string, string[]>)
        setErroGeral('Corrija os campos assinalados.')
      } else setErroGeral(err instanceof ErroApi ? err.message : 'Não foi possível gravar.')
    } finally {
      setAGravar(false)
    }
  }

  const texto = (k: keyof Valores, rotulo: string, extra: Partial<Parameters<typeof CampoTexto>[0]> = {}) => (
    <CampoTexto rotulo={rotulo} value={v[k]} onChange={(e) => mudar(k, e.target.value)} erro={erros[k]} {...extra} />
  )
  const taxa = (k: keyof Valores, rotulo: string) => texto(k, rotulo, { inputMode: 'decimal', disabled: comPagamentos })
  /** Os três valores calculados pela taxa sobre a base (sem IVA) têm o mesmo aspeto: o valor já calculado no campo. */
  const valorCalculado = (k: 'iva' | 'retencao' | 'seguranca_social', rotulo: string, tx: string) =>
    texto(k, rotulo, {
      inputMode: 'decimal',
      disabled: comPagamentos,
      value: mostrar(v[k], tx),
      ajuda: 'Calculado pela taxa sobre a base sem IVA. Pode alterar.',
    })
  function desenharCampo(k: string): ReactNode {
    switch (k) {
      case 'comissao':
        return (
          <CampoTexto
            rotulo="Comissão"
            value={c ? `${c.referencia} · ${c.transacao_referencia}` : '…'}
            disabled
            readOnly
          />
        )
      case 'consultor':
        return (
          <CampoSelecao
            rotulo="Consultor"
            required
            vazio="—"
            value={v.consultor}
            disabled={comPagamentos}
            onChange={(e) => escolher(e.target.value, '', { documento_original: '' })}
            opcoes={consultores.map(([id, nome]) => ({ valor: id, nome }))}
            erro={erros.consultor}
          />
        )
      case 'prestacao':
        return (
          <CampoSelecao
            rotulo="Prestação"
            vazio="— (sem prestação)"
            value={v.prestacao}
            onChange={(e) => escolher(v.consultor, e.target.value)}
            opcoes={prestacoes.map((p) => ({ valor: p.id!, nome: `${p.momento_nome} · ${formatarEuros(p.valor)}` }))}
            erro={erros.prestacao}
          />
        )
      case 'tipo':
        return (
          <CampoSelecao
            rotulo="Tipo de documento"
            required
            vazio="—"
            value={v.tipo}
            disabled={comPagamentos}
            onChange={(e) => mudar('tipo', e.target.value)}
            opcoes={(opcoes.data?.tipos ?? []).map((x) => ({ valor: x.id, nome: x.nome }))}
            erro={erros.tipo}
          />
        )
      case 'documento_original':
        return credito ? (
          <CampoSelecao
            rotulo="Documento retificado"
            required
            vazio="—"
            value={v.documento_original}
            disabled={comPagamentos}
            onChange={(e) => mudar('documento_original', e.target.value)}
            opcoes={(outros.data?.results ?? [])
              .filter((d) => d.tipo_categoria !== 'credito' && d.id !== documento?.id)
              .map((d) => ({ valor: d.id, nome: `${d.tipo_nome} ${[d.serie, d.numero].filter(Boolean).join('/')}` }))}
            erro={erros.documento_original}
          />
        ) : null
      case 'serie':
        return texto('serie', 'Série')
      case 'numero':
        return texto('numero', 'Número', { required: true })
      case 'data_emissao':
        return texto('data_emissao', 'Data de emissão', { type: 'date', required: true })
      case 'base':
        return texto('base', 'Base, sem IVA (€)', {
          inputMode: 'decimal',
          required: true,
          disabled: comPagamentos,
          ajuda: documento
            ? undefined
            : 'Proposta pelo CRM: o valor da prestação ou o que falta faturar a este consultor. Pode alterar.',
        })
      case 'taxa_iva':
        return taxa('taxa_iva', 'Taxa de IVA (%)')
      case 'iva':
        return valorCalculado('iva', 'IVA (€)', v.taxa_iva)
      case 'total':
        return <CampoTexto rotulo="Total do documento (€)" value={totalVisto} disabled readOnly />
      case 'taxa_retencao':
        return taxa('taxa_retencao', 'Taxa de retenção na fonte (%)')
      case 'retencao':
        return valorCalculado('retencao', 'Retenção na fonte (€)', v.taxa_retencao)
      case 'taxa_seguranca_social':
        return taxa('taxa_seguranca_social', 'Taxa de Segurança Social (%)')
      case 'seguranca_social':
        return valorCalculado('seguranca_social', 'Retenção Segurança Social (€)', v.taxa_seguranca_social)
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
        modulo="Faturação e Comissões"
        caminho="/faturacao/documentos"
        referencia={documento?.referencia ?? 'Novo'}
        titulo={documento ? 'Editar documento' : 'Registar documento de consultor'}
      />
      {comPagamentos && (
        <p className="aviso-duplicados">
          Este documento já tem pagamentos: os valores não mudam. Para os corrigir, registe uma nota de crédito.
        </p>
      )}
      {erroGeral && (
        <p className="erro" role="alert">
          {erroGeral}
        </p>
      )}
      <BlocosConfiguraveis
        def={ECRA_DOCUMENTO}
        modo="editar"
        personalizados={cp}
        campo={desenharCampo}
        erros={erros}
        abertoInicial={(b) => b.chave !== 'observacoes' || !!v.observacoes}
      />
      <div className="barra-gravar">
        <button
          type="button"
          className="botao-secundario"
          onClick={() =>
            navegar(documento ? `/faturacao/documentos/${documento.id}` : `/faturacao/comissoes/${comissaoId}`)
          }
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
