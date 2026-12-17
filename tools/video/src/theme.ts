import {staticFile} from 'remotion';

export const C = {
  nuit: '#08150F', fonce: '#0B2A1E', pine: '#0E3A31', green: '#145C45', fairway: '#2F7A55',
  sauge: '#A3C9B8', menthe: '#D7E7DE', blanc: '#FFFFFF',
};
export const F = {
  brand: '"Cinzel", Georgia, serif',
  display: '"Cormorant Garamond", Georgia, serif',
  body: '"Instrument Sans", system-ui, sans-serif',
};

const font = (family: string, file: string, weight: number, style = 'normal') =>
  `@font-face{font-family:"${family}";src:url(${staticFile('fonts/' + file)}) format("woff2");font-weight:${weight};font-style:${style};font-display:block}`;

export const FONTS_CSS = [
  font('Cinzel', 'cinzel-latin-700-normal.woff2', 700),
  font('Cormorant Garamond', 'cormorant-garamond-latin-600-normal.woff2', 600),
  font('Cormorant Garamond', 'cormorant-garamond-latin-700-normal.woff2', 700),
  font('Cormorant Garamond', 'cormorant-garamond-latin-600-italic.woff2', 600, 'italic'),
  font('Cormorant Garamond', 'cormorant-garamond-latin-700-italic.woff2', 700, 'italic'),
  font('Instrument Sans', 'instrument-sans-latin-400-normal.woff2', 400),
  font('Instrument Sans', 'instrument-sans-latin-500-normal.woff2', 500),
  font('Instrument Sans', 'instrument-sans-latin-600-normal.woff2', 600),
  font('Instrument Sans', 'instrument-sans-latin-700-normal.woff2', 700),
].join('\n');
