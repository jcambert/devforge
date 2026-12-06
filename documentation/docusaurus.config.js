module.exports = {
 title: 'DevForge', tagline: 'Construire · Sécuriser · Livrer · Observer',
 url: 'https://docs.devforge.test', baseUrl: '/', onBrokenLinks: 'throw',
 favicon: 'img/logo.svg', i18n: { defaultLocale: 'fr', locales: ['fr'] },
 markdown: { mermaid: true }, themes: ['@docusaurus/theme-mermaid'],
 presets: [['classic', {docs: {routeBasePath: '/', sidebarPath: './sidebars.js'}, blog: false, theme: {customCss: './src/css/custom.css'}}]],
 themeConfig: { navbar: {title: 'DevForge', logo: {alt: 'DevForge', src: 'img/logo.svg'}, items: [{type: 'docSidebar', sidebarId: 'guide', position: 'left', label: 'Documentation'}]}, footer: {style: 'dark', copyright: 'DevForge · Documentation technique · v0.4.0'}, colorMode: {respectPrefersColorScheme: true} }
};
