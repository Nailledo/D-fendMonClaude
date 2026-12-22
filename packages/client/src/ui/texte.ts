/** Typographie française : espaces insécables devant la ponctuation haute et entre un nombre et son unité. */
export const typo = (s: string) => s.replace(/ (?=[%;:!?»])/g, '\u00a0').replace(/« /g, '«\u00a0').replace(/(\d) (?=(?:s|PV|or|points?|vies?|étoiles?)(?![\p{L}]))/gu, '$1\u00a0');
