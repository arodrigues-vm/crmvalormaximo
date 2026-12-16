/// <reference types="vite/client" />
/// <reference types="vite-plugin-pwa/client" />
declare module '@fontsource-variable/inter'

interface ImportMetaEnv {
  /** Código curto do Git da versão instalada (escrito por infra/instalar-vps.sh). */
  readonly VITE_VERSAO?: string
}
