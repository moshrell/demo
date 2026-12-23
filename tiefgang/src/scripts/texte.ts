// Titel und Sätze der Arbeitsschritte. Ohne 3D, damit sie schon da sind, bevor das Modell geladen ist.
import type { Leitung } from './rechner';
export type ArbeitName = 'hausanschluss' | 'einfahrt' | 'keller' | 'baugrube';
type W = { leitungen: Leitung[]; stein: 'grau' | 'anthrazit' | 'natur'; daemmung: boolean; keller: boolean; platte: boolean };
const NAME: Record<Leitung, string> = { abwasser: 'Abwasser', wasser: 'Wasser', strom: 'Strom', glasfaser: 'Glasfaser' }, TIEFE: Record<Leitung, string> = { abwasser: '1,5', wasser: '1,2', strom: '0,8', glasfaser: '0,8' };
const fest = (s: string) => s.replace(/(\d) (c?m)\b/g, '$1\u00a0$2');
export function texte(a: ArbeitName, o: W): { titel: string; text: string }[] {
  const l = o.leitungen.length ? o.leitungen : (['wasser'] as Leitung[]), tief = l.map((k) => TIEFE[k]).sort().at(-1);
  const t: [string, string][] = {
    hausanschluss: [
      ['Leitungen orten', 'Mit den Plänen der Netzbetreiber markieren wir den Weg und alte Leitungen.'],
      ['Graben ausheben', `Der Minibagger passt durch 1,40 m. Tiefe: ${tief} m.`],
      ['Leitungen verlegen', `${l.map((k) => NAME[k]).join(', ')}: im Sandbett, kein Stein drückt.`],
      ['Verfüllen', 'Warnband, dann Erde in Lagen zurück und festgestampft. So sackt nichts ab.'],
      ['Fertig: Garten zu', 'Rasen drauf, Baustelle weg. Im Haus brennt Licht und das Wasser läuft.'],
    ],
    einfahrt: [
      ['Boden abtragen', '45 cm kommen raus, Mutterboden trägt kein Auto. Der Kipper fährt alles ab.'],
      ['Schotter einbauen', 'Der Raupendumper kippt die Tragschicht vor sich her. Darin versickert Regen.'],
      ['Walzen', 'Die Tandemwalze verdichtet Lage für Lage, sonst gibt es bald Fahrspuren.'],
      ['Pflastern', { grau: 'Betonpflaster in Grau', anthrazit: 'Betonpflaster in Anthrazit', natur: 'Naturstein' }[o.stein] + ' im Splittbett, eingefasst von Randsteinen in Beton.'],
      ['Fertig: Auto rein', 'Kanten mit Erde angefüllt, der Rasen schließt an, das Auto steht trocken.'],
    ],
    keller: [
      ['Nässe von außen', 'Nässe drückt von außen durch die Wand. Farbe von innen hält das nicht auf.'],
      ['Wand freilegen', 'Bis zur Sohle, nie tiefer. In echt in Abschnitten, hier am Stück gezeigt.'],
      ['Wand abdichten', o.daemmung ? 'Reinigen, Bitumen in zwei Lagen, Dämmplatten, Noppenbahn als Schutz.' : 'Reinigen, Bitumen in zwei Lagen, Noppenbahn als Schutz.'],
      ['Drainage und Kies', 'Das Rohr am Wandfuß führt das Wasser weg, bevor es an die Wand kommt.'],
      ['Fertig: Keller trocken', 'Erde zurück, verdichtet, Rasen drüber. Das Wasser läuft jetzt außen vorbei.'],
    ],
    baugrube: [
      ['Mutterboden sichern', 'Die oberen 30 cm bleiben bei Ihnen, für den Garten nach dem Bau.'],
      ['Baugrube ausheben', o.keller ? 'Rund 2,40 m tief, Wände schräg gegen Nachrutschen. Kipper fahren im Wechsel.' : 'Rund 80 cm bis auf tragfähigen Boden. Kipper fahren im Wechsel.'],
      ['Tragschicht', 'Schotter als frostsichere Lage, verdichtet. Darauf steht Ihr Haus.'],
      ...(o.platte ? [['Bodenplatte gießen', 'Schalung, Folie, Stahlmatten, dann pumpt der Fahrmischer den Beton hinein.'] as [string, string]] : []),
      ['Bereit fürs Haus', o.platte ? 'Eben, tragfähig, eingemessen. Sobald der Beton trägt, kann der Rohbau anfangen.' : 'Eben, tragfähig, eingemessen. Übergabe an die Firma, die Ihre Bodenplatte baut.'],
    ],
  }[a] as [string, string][];
  return t.map(([titel, text]) => ({ titel, text: fest(text) }));
}
export const RUHE = { titel: 'Wir stehen bereit.', text: 'Wählen Sie eine Arbeit. Hier sehen Sie dann den Ablauf und den Startpreis.' };
