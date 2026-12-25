"""Vocabulário e padrões da escrita acadêmica em português do Brasil.

Cada termo é (nome, expressão regular, sugestão). O nome identifica o termo em ``ignore_terms``; a expressão
cobre as flexões de gênero, número e conjugação.
"""

from __future__ import annotations

Term = tuple[str, str, str]

_AR = "(?:ar|ando|ad[oa]s?|o|as?|amos|am|ei|ou|aram|ava|avam|ará|arão|aria|ariam|arem|e|es|em|emos|asse|assem)"
_ER = "(?:er|endo|id[oa]s?|o|es?|emos|em|i|eu|eram|ia|iam|erá|erão|eria|eriam|erem|a|am|esse|essem)"
_IR = "(?:ir|indo|íd[oa]s?|id[oa]s?|o|es?|i|em|imos|iu|iram|ia|iam|irá|irão|iria|iriam|irem|a|am|isse|issem)"
_IMPORTANT = "(?:fundamental|crucial|essencial|vital|central|primordial|determinante|decisivo)"

# AI001: clichês típicos de texto gerado por IA, raros em artigos escritos por pessoas
AI_CLICHES: list[Term] = [
    ("mergulhar em", r"mergulh(?:ar|ando|a|am|amos|ou|aram) (?:n[oa]s?|em|profundamente)", "examinar ou analisar"),
    ("tapeçaria", r"(?:rica |complexa |intrincada )?tapeçaria (?:de|cultural|social)", "apague; descreva os componentes"),
    ("desbloquear o potencial", rf"(?:desbloque|destrav|liber){_AR} (?:todo )?o (?:pleno |verdadeiro )?potencial", "permitir, ou diga o que muda"),
    ("aproveitar o poder", rf"(?:aproveit|explor|alavanc){_AR} (?:todo )?o (?:poder|pleno potencial) d[aeo]s?", "usar"),
    ("em constante evolução", r"em constante (?:evolução|transformação|mudança)", "diga o que mudou e quando"),
    ("em rápida evolução", r"(?:em rápida evolução|rapidamente em evolução)", "diga o que mudou e quando"),
    ("ritmo acelerado", r"mundo (?:de ritmo )?acelerado", "apague; comece pelo problema concreto"),
    ("testemunho de", r"(?:serve|servem|é|são|como) um (?:verdadeiro )?testemunho d[aeo]s?", "mostra ou confirma"),
    ("farol de", r"(?:um )?farol d[ae] (?:esperança|inovação|conhecimento|progresso)", "exemplo de"),
    ("divisor de águas", r"(?:um |verdadeiro )*divisor de águas", "diga o que mudou, com dados"),
    ("intrincada relação", r"intrincad[oa]s? (?:relaç|interaç|teia|rede|dança|conex|equilíbrio)\w*", "relação, interação ou rede"),
    ("dança entre", r"(?:delicada|complexa|intrincada) dança entre", "relação entre"),
    ("navegar pelas complexidades", rf"naveg{_AR} (?:pel[oa]s?|n[oa]s?) (?:complex\w+|desafios|cenário|águas|nuances)", "lidar com"),
    ("não pode ser subestimado", r"não (?:pode|podem|deve|devem) ser (?:subestimad|exagerad|negligenciad)[oa]s?", "mostre o efeito medido"),
    ("transformador", r"potencial transformador", "efeito possível (seja concreto)"),
    ("na vanguarda", r"na vanguarda (?:d[aeo]s? (?:inovação|tecnologia|transformação|pesquisa)|tecnológica)", "entre os primeiros a"),
    ("ferramenta poderosa", r"(?:ferramentas? (?:extremamente |incrivelmente )?poderosas?|poderosas? ferramentas?)", "ferramenta; diga o que ela faz"),
    ("mudança de jogo", r"(?:mudança de jogo|mud(?:a|ou|ar|ando) o jogo|virada de chave|game[- ]changer)", "avanço; diga qual"),
    ("abrir um leque", rf"abr{_IR} um (?:leque|mundo|universo) de (?:possibilidades|oportunidades)", "permitir; cite os casos"),
    ("jornada", r"jornada (?:rumo a|em direção a|de descoberta|transformadora|fascinante)", "processo ou etapa"),
    ("revolucionar", rf"revolucion{_AR} (?:a forma|a maneira|o modo|o campo|a área|o setor|a indústria)", "mudar; diga o quê"),
    ("integração perfeita", r"(?:integração (?:perfeita|harmoniosa|sem costura)|integra(?:-se)? perfeitamente)", "integração; explique como funciona"),
]

# AI007: expressões normais isoladas, que os modelos de IA acumulam no mesmo trecho.
OVERUSED_BY_AI: list[Term] = [
    ("papel fundamental", rf"(?:um )?papel (?:cada vez mais )?(?:{_IMPORTANT[3:-1]})|(?:fundamental|crucial|vital) papel", "diga qual é o efeito"),
    ("não apenas, mas também", r"não (?:apenas|só|somente)\b[^.;]{3,120}\b(?:mas|como) (?:também|ainda)", "afirme as duas coisas diretamente"),
    ("vale ressaltar", r"(?:vale|cabe|importante|crucial|fundamental) (?:ressaltar|destacar|salientar|notar)", "apague e afirme o fato"),
    ("cenário atual", r"(?:n[oe]|d[oe]|o)(?:ss[ea])? (?:atual cenário|cenário (?:atual|contemporâneo|global|tecnológico|digital))", "nomeie o contexto concreto"),
    ("insights", r"(?:insights? (?:valios|important|profund|significativ|relevant)\w*|valiosos insights|(?:perspectivas|contribuições|informações) valiosas)", "diga o que se aprende"),
    ("implicações", r"(?:implicações|contribuições|avanços) (?:significativ|important|profund|relevant)\w+", "diga quais"),
    ("impacto significativo", r"impactos? (?:significativ|profund|positiv|transformador)\w*", "dê a medida do efeito"),
    ("abordagem inovadora", r"(?:abordage(?:m|ns)|solução|soluções|método|metodologia|ferramenta) (?:inovador|holístic|abrangente|robust|promissor|multifacetad|integrad)\w*", "diga o que ela faz"),
    ("lançar luz", rf"(?:lanç{_AR}|joga(?:r|ndo)) (?:uma )?(?:nova )?luz sobre", "explicar ou mostrar"),
    ("abrir caminho", rf"(?:abr{_IR}|paviment{_AR}) (?:o |novos )?caminhos? para", "permitir, ou cite o próximo passo"),
    ("ampla gama", r"(?:uma )?(?:ampla|vasta|grande|extensa) (?:gama|variedade) de", "cite os casos ou o número"),
    ("desafios e oportunidades", r"(?:desafios e (?:as )?oportunidades|oportunidades e (?:os )?desafios)", "cite um desafio concreto"),
    ("fomentar", rf"foment{_AR} (?:a |o |um |uma )?(?:inovação|colaboração|cultura|diálogo|desenvolvimento|ambiente)", "apoiar; diga como"),
    ("de forma eficaz", r"de (?:forma|maneira|modo) (?:mais )?(?:eficaz|eficiente|significativa|abrangente|holística|robusta|integrada|assertiva|estratégica)", "dê a medida ou apague"),
    ("avanço do conhecimento", r"(?:contribu\w+|contribuição) (?:significativamente )?para (?:o avanço|o desenvolvimento|a compreensão|o campo|o debate|a consolidação)", "diga o que o leitor passa a saber"),
    ("cada vez mais", r"(?:mundo|sociedade|ambiente|contexto|mercado|cenário) cada vez mais", "dê a data ou o dado"),
    ("essencial para garantir", rf"(?:é|são|torna-se|tornam-se) {_IMPORTANT}(?:is)? para (?:garantir|assegurar|promover|o sucesso|a compreensão)", "diga o que acontece sem isso"),
    ("destacando a importância", r"(?:destacando|ressaltando|evidenciando|reforçando|enfatizando) (?:a|sua) (?:importância|necessidade|relevância)", "comece outra frase com o motivo"),
    ("promovendo", r"(?<=, )(?:promovendo|garantindo|proporcionando|possibilitando|fortalecendo|contribuindo para) (?:um|uma|o|a|os|as|maior|mais)", "comece outra frase"),
    ("em suma", r"^(?:em suma|em resumo|em síntese|em última análise|por fim)\b,?", "apague o sinalizador"),
    ("pesquisas futuras", r"(?:futuras pesquisas|pesquisas futuras|estudos futuros|futuros estudos)", "nomeie a pergunta em aberto"),
    ("potencializar", rf"potencializ{_AR}", "aumentar; dê a medida"),
    ("miríade de", r"(?:uma )?miríade de", "muitos, ou dê o número"),
    ("sinergia", r"sinergias? (?:entre|única|perfeita|poderosa)|sinergicamente", "combinação ou efeito conjunto"),
    ("robusto", r"(?:robust[oa]s? e (?:escaláve|eficient|abrangent|confiáve)\w+|(?:framework|arcabouço|análise|estrutura) robust[oa])", "diga o que foi testado"),
]

# AI002: aberturas genéricas, procuradas na primeira frase de cada parágrafo
AI_OPENINGS: list[tuple[str, str]] = [
    (
        r"^(?:n[oe]|em um|num)(?:ss[ea]|st[ea])? (?:atual )?(?:cenário|mundo|contexto|panorama|era|sociedade)(?: atual| de hoje| contemporâne[oa]| moderno| digital)?,? (?:cada vez mais|em constante|em rápida|marcad[oa] pel|altamente|acelerad|globalizad|hiperconectad)",
        "Apague a introdução genérica e comece pelo problema de pesquisa.",
    ),
    (
        r"^n[oa] (?:atual )?(?:cenário|era|paisagem|panorama) (?:digital|tecnológic[oa]|atual da|contemporâne[oa] da)\b",
        "Comece pelo problema técnico concreto.",
    ),
    (
        r"^com o (?:rápido |crescente |constante |acelerado |contínuo )?(?:avanço|advento|crescimento) (?:da|das|de novas) (?:tecnologias?|inteligência artificial|internet|era digital)\b",
        "Corte o aquecimento e comece pelo objeto do estudo.",
    ),
    (
        r"^desde (?:os primórdios|o início dos tempos|os tempos mais remotos|a antiguidade|sempre)\b",
        "Amplo demais. Comece dentro do recorte do trabalho.",
    ),
    (r"^ao longo da história(?: da humanidade)?,", "Amplo demais. Comece dentro do recorte do trabalho."),
    (
        r"^(?:à medida que|conforme) a (?:tecnologia|inteligência artificial|sociedade) (?:continua a |segue )?(?:evolu|avanç)\w+",
        "Abertura genérica. Comece pela lacuna que o trabalho trata.",
    ),
    (
        r"^(?:nos dias (?:atuais|de hoje)|hoje em dia|na atualidade)\b",
        "Expressão vaga de tempo. Dê a data ou o dado.",
    ),
    (
        r"^nos últimos anos,?\s+.{0,80}\b(?:tem|têm|vem|vêm) (?:se (?:tornad|consolidad|destacad)|ganhad|atraíd|despertad|emergid|revolucion)\w*",
        "Evite 'Nos últimos anos...'. Cite uma tendência com número e fonte.",
    ),
]

_POINT = "(?:ressaltar|destacar|salientar|frisar|enfatizar|sublinhar|mencionar|lembrar|notar|observar|pontuar|assinalar|registrar|mencionar)"

# AI003: enchimento e sinalização vazia
WEAK_HEDGES: list[Term] = [
    ("vale ressaltar que", rf"(?:vale|cabe|cumpre|convém|importa) (?:a pena )?{_POINT}(?:,? (?:também|ainda|aqui),?)? que", "apague; afirme o fato"),
    ("é importante ressaltar que", rf"é (?:importante|interessante|válido|necessário|preciso|fundamental|crucial|relevante|pertinente) {_POINT} que", "apague; afirme o fato"),
    ("deve-se ressaltar que", rf"(?:deve-se|pode-se|há que se|há de se) {_POINT} que", "apague; afirme o fato"),
    ("ressalta-se que", r"(?:ressalta|destaca|salienta|frisa|enfatiza|sublinha)-se(?:,? (?:também|ainda),?)? que", "apague; afirme o fato"),
    ("é evidente que", r"é (?:evidente|notório|inegável|indiscutível|sabido|óbvio) que", "apague ou cite a evidência"),
    ("devido ao fato de", r"(?:devido ao|pelo|em (?:virtude|razão|função|decorrência) do) fato de(?: que)?", "porque"),
    ("apesar do fato de", r"(?:apesar do|a despeito do) fato de(?: que)?", "embora"),
    ("com o intuito de", r"(?:com o|no) (?:intuito|propósito|fito) de|com a finalidade de", "para"),
    ("no que diz respeito a", r"no que (?:diz respeito|se refere|concerne|tange|toca) (?:a|ao|aos|à|às)(?!\w)", "sobre, quanto a, ou comece pelo assunto"),
    ("em nível de", r"a nível de", "em, no âmbito de, ou apague"),
    ("tendo em vista que", r"(?:tendo em vista|haja vista|levando em conta o fato de|considerando o fato de) que", "porque ou como"),
    ("no presente momento", r"n[oe](?:ste)? (?:presente|exato|atual) momento", "agora"),
    ("a grande maioria", r"a (?:grande|vasta|imensa|esmagadora) maioria", "a maioria, ou dê a porcentagem"),
    ("um grande número de", r"(?:um (?:grande|elevado|significativo) número|uma (?:grande|elevada) quantidade) de", "muitos, ou dê o número"),
    ("ter a capacidade de", r"(?:tem|têm|possui|possuem|apresenta|apresentam) a capacidade de", "pode, consegue"),
    ("faz-se necessário", r"(?:faz-se|fazem-se|se faz|se fazem|torna-se|tornam-se) (?:necessári|imprescindíve|mister)\w*", "é necessário, ou diga quem deve fazer"),
    ("de uma forma geral", r"de (?:uma )?(?:forma|maneira|modo) geral", "em geral, ou apague"),
    ("no âmbito de", r"no bojo d[aeo]s?|no seio d[aeo]s?", "em"),
    ("diante do exposto", r"(?:diante|em face|à luz|a partir) d(?:o|e tudo que foi) (?:exposto|supracitado|acima)", "portanto, ou repita a premissa"),
    ("vir a ser", r"(?:vem|vêm|pode vir|podem vir) a ser", "é, será ou seria"),
    ("gerundismo", r"(?:vou|vai|vamos|vão|irá|irão|iremos|poderá|poderão|deverá|deverão) estar \w+(?:ando|endo|indo)", "use o infinitivo: 'vamos analisar', não 'vamos estar analisando'"),
]

# Substantivo que esconde um verbo -> verbo
NOMINALIZATIONS: dict[str, str] = {
    "análise": "analisar", "análises": "analisar", "avaliação": "avaliar", "avaliações": "avaliar",
    "comparação": "comparar", "comparações": "comparar", "coleta": "coletar", "investigação": "investigar",
    "identificação": "identificar", "validação": "validar", "implementação": "implementar",
    "verificação": "verificar", "medição": "medir", "medições": "medir", "seleção": "selecionar",
    "classificação": "classificar", "otimização": "otimizar", "treinamento": "treinar", "cálculo": "calcular",
    "revisão": "revisar", "descrição": "descrever", "discussão": "discutir", "aplicação": "aplicar",
    "levantamento": "levantar", "mapeamento": "mapear", "caracterização": "caracterizar",
    "interpretação": "interpretar", "leitura": "ler", "transcrição": "transcrever", "tabulação": "tabular",
    "codificação": "codificar", "extração": "extrair", "determinação": "determinar", "observação": "observar",
    "monitoramento": "monitorar", "quantificação": "quantificar", "simulação": "simular",
}  # fmt: skip
# "da análise dos dados" esconde "analisar os dados", mas "análise de variância" é o nome de um método
_OBJECT = r"(?:d[oa]s?|de (?:dados|tod[oa]s|cada|amb[oa]s))"
NOMINAL_VERBS = rf"(?:realiz{_AR}|efetu{_AR}|execut{_AR}|conduz{_IR}|fez|fizeram|fazer|fazemos|fizemos|proced(?:er|eu|emos|eram|endo))"

# AI004: verbo vazio + substantivo -> verbo direto (os pares com NOMINALIZATIONS são gerados na regra)
ZOMBIE_NOUNS: list[Term] = [
    ("fazer uso de", r"(?:fazer|faz|fazem|fazemos|fez|fizeram|fizemos|fazendo) uso d[aeo]s?(?! (?:\w+ )?(?:drog|álcool|medic|subst|tabaco|cigarr|anticoncep|psicot|crack|maconha|coca|insulin|contracep))", "usar"),
    ("levar em consideração", rf"lev{_AR} em (?:consideração|conta)", "considerar"),
    ("chegar à conclusão", r"cheg(?:ar|ou|aram|amos|a|am|ando) à conclusão", "concluir"),
    ("tomar a decisão", r"tom(?:ar|ou|aram|amos|a|am|ando) (?:a|uma) decisão de", "decidir"),
    ("dar início a", r"(?:dar|deu|deram|dá|dão|dando|demos) início (?:a|ao|aos|à|às)(?!\w)", "iniciar"),
    ("ter impacto em", r"(?:ter|tem|têm|teve|tiveram|tendo) (?:um )?(?:impacto|efeito|influência) (?:em|n[oa]s?|sobre)", "afetar"),
    ("exercer influência", rf"exerc{_ER} (?:uma )?influência (?:em|n[oa]s?|sobre)", "influenciar"),
    ("apresentar melhoria", r"apresent(?:ar|ou|aram|a|am|ando) (?:uma )?(?:melhoria|melhora) (?:de|em|n[oa]s?)", "melhorar"),
    ("ocasionar aumento", r"(?:ocasion|provoc|caus|acarret|promov|ger)(?:ar|er|ou|eu|aram|eram|a|e|am|em|ando|endo) (?:um |uma |o |a )?(?:aumento|elevação|redução|diminuição) (?:em|d[aeo]s?|n[oa]s?)", "aumentar ou reduzir"),
    ("dar suporte a", r"(?:dar|dá|dão|deu|deram|dando) suporte (?:a|ao|aos|à|às)(?!\w)", "apoiar"),
]

# AI005: palavras rebuscadas ou infladas -> português claro
INFLATED_WORDS: list[Term] = [
    ("supracitado", r"supra(?:citad|mencionad|referid)[oa]s?|sobredit[oa]s?|acima (?:citad|mencionad|referid)[oa]s?", "esse, ou repita o nome"),
    ("outrossim", r"outrossim", "também"),
    ("destarte", r"destarte|dessarte", "assim"),
    ("hodierno", r"hodiern(?:[oa]s?|amente)", "atual, hoje"),
    ("mister", r"(?:é|faz-se|se faz) mister", "é necessário"),
    ("mormente", r"mormente", "principalmente"),
    ("precípuo", r"precípu[oa]s?|precipuamente", "principal"),
    ("conquanto", r"conquanto", "embora"),
    ("porquanto", r"porquanto", "porque"),
    ("inobstante", r"inobstante", "apesar de, mesmo assim"),
    ("elucidar", rf"elucid{_AR}", "explicar ou esclarecer"),
    ("ensejar", rf"ensej{_AR}", "permitir ou causar"),
    ("vislumbrar", rf"vislumbr{_AR}", "ver ou prever"),
    ("perpassar", rf"perpass{_AR}", "atravessar ou passar por"),
    ("alavancar", rf"alavanc{_AR}", "aumentar ou usar"),
    ("operacionalizar", rf"operacionaliz{_AR}", "aplicar ou pôr em prática"),
    ("oportunizar", rf"oportuniz{_AR}", "permitir ou oferecer"),
    ("robustecer", rf"robustec{_ER}", "fortalecer"),
    ("coadunar", rf"coadun{_AR}(?:-se)?", "combinar ou concordar"),
    ("adentrar", rf"adentr{_AR}", "entrar em"),
    ("ubíquo", r"ubíqu[oa]s?", "comum, em toda parte"),
    ("plêiade", r"plêiade de", "grupo de"),
    ("multifacetado", r"multifacetad[oa]s?", "com vários aspectos (cite-os)"),
    ("holístico", r"holístic[oa]s?|holisticamente", "completo, ou diga o que inclui"),
    ("primordial", r"primordia(?:l|is)|primordialmente", "principal"),
    ("exacerbar", rf"exacerb{_AR}", "piorar ou aumentar"),
    ("mitigar", rf"mitig{_AR}", "reduzir (aceito em gestão de riscos)"),
    ("no tocante a", r"no tocante (?:a|ao|aos|à|às)(?!\w)|no concernente (?:a|ao|à)(?!\w)", "sobre, quanto a"),
    ("à guisa de", r"à guisa de", "como"),
]

# AI006: exagero e intensificadores sem medida
EMPTY_INTENSIFIERS: list[Term] = [
    ("de suma importância", r"de (?:suma|extrema|vital|fundamental) importância", "importante, ou diga por quê"),
    ("revolucionário", r"(?:abordagem|método|modelo|técnica|tecnologia|solução|ferramenta|algoritmo|sistema|proposta|resultado)s? revolucionári[oa]s?", "descreva o avanço com números"),
    ("sem precedentes", r"sem precedentes", "dê a comparação em números"),
    ("inovador", r"(?:altamente|extremamente|verdadeiramente|totalmente) inovador(?:a|es|as)?", "diga o que é novo"),
    ("drasticamente", r"drasticamente", "dê a porcentagem"),
    ("extremamente", r"extremamente", "dê a medida, ou apague"),
    ("extraordinário", r"extraordinariamente|resultados? extraordinários?", "dê a medida exata"),
    ("impressionante", r"impressionantes?|impressionantemente", "dê a medida exata"),
    ("notável", r"notavelmente", "dê a medida exata"),
    ("incrível", r"incríve(?:l|is)|incrivelmente", "dê a medida exata"),
    ("imensamente", r"imensamente|enormemente|vastamente", "dê a medida"),
    ("indubitavelmente", r"indubitavelmente|inegavelmente|indiscutivelmente|inquestionavelmente", "apague ou cite a evidência"),
    ("sem esforço", r"sem esforço|perfeitamente integrad[oa]s?", "meça o tempo ou o trabalho"),
    ("verdadeiramente", r"verdadeiramente", "apague"),
    ("profundamente", r"(?:impact|transform|alter|revolucion)\w+ profundamente", "diga o efeito concreto"),
    ("inigualável", r"inigualáve(?:l|is)|incomparáve(?:l|is)|insuperáve(?:l|is)", "cite a comparação"),
]

# AC001: contrações da fala e coloquialismos
SPOKEN_FORMS: list[Term] = [
    ("pra", r"pras?(?!-)", "para, para a"),
    ("pro", r"pros?(?! (?:labore|rata|forma|bono|tempore|et|reitor)\b)(?!-)", "para o"),
    ("tá", r"tá|tava|tavam", "está, estava"),
    ("né", r"né", "apague"),
]
INFORMAL_PHRASES: list[Term] = [
    ("a gente", r"a gente", "nós, ou use a primeira pessoa do plural"),
    ("um monte de", r"um monte de|um montão de", "muitos, ou dê o número"),
    ("tipo assim", r"tipo assim", "apague"),
    ("dar um jeito", r"(?:dar|deu|dando) um jeito", "resolver"),
    ("botar", r"botar|botou|botando", "colocar"),
    ("bacana", r"bacanas?", "bom; diga por quê"),
    ("super", r"super (?:fácil|fáceis|rápid[oa]s?|simples|important\w+|bem|legal)", "muito, ou dê a medida"),
    ("bem legal", r"(?:bem|muito|super) legal", "bom; diga por quê"),
    ("com certeza", r"com certeza", "apague ou cite a evidência"),
    ("hoje em dia", r"hoje em dia", "hoje, ou dê a data"),
    ("bater de frente", r"bat(?:er|e|em|eu) de frente", "contradizer ou competir"),
    ("dar conta de", r"(?:dar|dá|dão|deu) conta do recado", "resolver"),
    ("e por aí vai", r"e por aí (?:vai|afora)|e assim por diante", "complete a lista"),
]

# ST001: contrastes formulaicos
CONTRAST_PATTERNS: list[tuple[str, str]] = [
    (
        r"\bnão (?:é|são|foi|era|se trata|trata-se) (?:apenas|só|somente|meramente|simplesmente) (?:um|uma|de um|de uma|de)\b.{3,90}(?:;|,|—|–|---|\.)\s*(?:é|são|trata-se|mas (?:é|sim)|e sim)\b",
        "Evite o molde 'Não é apenas X, é Y'. Diga o que a coisa é.",
    ),
    (
        r"\bmais (?:do )?que (?:apenas |simplesmente )?(?:um|uma) (?:mer[oa]|simples)\b.{2,70}(?:,|—|–|---)",
        "Evite 'Mais do que um simples X, ...'. Faça a afirmação direta.",
    ),
    (
        r"\bnão se trata (?:apenas |só |somente )?de\b.{3,80}(?:;|,|—|–|---)\s*(?:trata-se|mas (?:sim )?de) (?:um|uma)\b",
        "Evite 'Não se trata de X, mas de Y'. Afirme Y.",
    ),
]

# ST002: adjetivos vagos que aparecem em trios (radicais, sem a flexão)
TRIAD_BUZZWORDS: tuple[str, ...] = tuple(
    """
    robust escaláve escalave eficient eficaz eficac inovador abrangent dinâmic versáti confiáve precis flexíve
    intuitiv coes holístic adaptativ adaptáve resilient transparent significativ impactant complex intrincad
    multifacetad crucia vita essencia poderos modern sofisticad modular acessíve consistent coerent rigoros ági
    colaborativ inclusiv sustentáve estratégic integrad personalizad segur rápid clar concis
    """.split()
)

# ST004: conectivos mecânicos no início da frase
MECHANICAL_TRANSITIONS: tuple[str, ...] = (
    "além disso", "além do mais", "ademais", "adicionalmente", "outrossim", "consequentemente",
    "por conseguinte", "portanto", "desse modo", "deste modo", "dessa forma", "desta forma", "dessa maneira",
    "desta maneira", "assim sendo", "sendo assim", "nesse sentido", "neste sentido", "nesse contexto",
    "neste contexto", "nessa perspectiva", "nesta perspectiva", "diante disso", "com isso", "por sua vez",
    "do mesmo modo", "da mesma forma", "igualmente", "não obstante", "por outro lado", "logo", "assim",
)  # fmt: skip

# ST006: conclusões formulaicas
AI_CONCLUSIONS: list[tuple[str, str]] = [
    (
        r"^(?:em conclusão|concluindo|em suma|em resumo|em síntese),?\s+(?:est[ea]|o presente|a presente|noss[oa])\s+(?:artigo|trabalho|estudo|pesquisa|relatório|análise)\b",
        "Evite 'Em conclusão, este trabalho...'. Comece pelo resultado principal.",
    ),
    (
        r"\babr(?:e|em|indo|iu|ir) (?:novos |novas |um )?(?:caminhos?|portas|perspectivas|horizontes|leque)\b.{0,40}\b(?:futur|pesquisas|estudos|investigaç)\w*",
        "Clichê vago. Nomeie uma ou duas perguntas em aberto.",
    ),
    (
        r"^(?:em última análise|olhando para o futuro|à medida que (?:avançamos|olhamos para o futuro)),?",
        "Fecho jornalístico. Diga o próximo passo concreto.",
    ),
    (
        r"\b(?:espera-se|esperamos) que (?:est[ea]|o presente|a presente) (?:trabalho|estudo|artigo|pesquisa) (?:possa )?(?:inspir|incentiv|sirva de inspiração|motiv)\w*",
        "Fecho formulaico. Diga o que o resultado permite fazer.",
    ),
]

_STUDIES = "(?:estudos|pesquisas|trabalhos|investigações|artigos)"
_SHOW = "(?:têm )?(?:mostra|demonstra|indica|sugere|aponta|revela|evidencia|comprova|confirma|afirma|relata|defende)(?:m|do|ram)?"

# LX003: afirmações sobre a literatura que pedem citação
VAGUE_LITERATURE_CLAIMS: list[str] = [
    rf"\b{_STUDIES} (?:recentes|anteriores|prévios|prévias) {_SHOW}\b",
    rf"\b(?:diversos|diversas|vários|várias|muitos|muitas|inúmeros|inúmeras|alguns|algumas) (?:{_STUDIES[3:-1]}|autores|autoras|pesquisadores|especialistas) {_SHOW}\b",
    rf"^{_STUDIES} {_SHOW} que\b",
    rf"\ba literatura (?:científica |especializada |da área )?(?:têm |tem )?{_SHOW}\b",
    r"\bsegundo (?:especialistas|pesquisadores|estudiosos|estudos|pesquisas)\b",
    r"\bé (?:amplamente|largamente|bem) (?:conhecido|aceito|reconhecido|documentado|estabelecido) (?:que|na literatura)\b",
]

# ST005: particípios irregulares e particípios que descrevem um estado
IRREGULAR_PARTICIPLES: frozenset[str] = frozenset(
    p + ending
    for p in "feit dit escrit descrit vist revist post propost expost dispost impost abert cobert descobert pag gast eleit aceit impress expuls suspens inclus".split()
    for ending in ("o", "a", "os", "as")
) | {"entregue", "entregues"}
STATIVE_PARTICIPLES: frozenset[str] = frozenset(
    p + ending
    for p in """
    relacionad associad basead compost constituíd formad localizad situad caracterizad limitad conhecid interessad
    ligad vinculad indicad determinad adequad elevad complicad variad privad dedicad voltad necessitad
    """.split()
    for ending in ("o", "a", "os", "as")
)
