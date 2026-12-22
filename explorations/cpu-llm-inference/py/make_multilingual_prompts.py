"""Prompts in 12 languages, answered without the reasoning phase, to exercise rare tokens. usage: make_multilingual_prompts.py fit|test MAX > requests
Two questions per language for fitting the output-head sketch, two others for testing it."""
import sys
from chat import Chat
P = {
 "hu": ["Magyarázd el röviden, hogyan keletkezik az eső.", "Írj egy rövid mesét egy macskáról, aki a tengerhez utazik.", "Miben jobb a vonat, mint az autó? Írj három bekezdést.", "Mesélj a könyvnyomtatás történetéről."],
 "es": ["Explica brevemente cómo se forma la lluvia.", "Escribe un cuento corto sobre un gato que viaja al mar.", "¿Qué ventajas tiene el tren frente al coche? Escribe tres párrafos.", "Cuéntame la historia de la imprenta."],
 "fr": ["Explique brièvement comment se forme la pluie.", "Écris un court conte sur un chat qui voyage jusqu'à la mer.", "Quels sont les avantages du train par rapport à la voiture ? Écris trois paragraphes.", "Raconte-moi l'histoire de l'imprimerie."],
 "de": ["Erkläre kurz, wie Regen entsteht.", "Schreibe ein kurzes Märchen über eine Katze, die ans Meer reist.", "Welche Vorteile hat der Zug gegenüber dem Auto? Schreibe drei Absätze.", "Erzähle mir die Geschichte des Buchdrucks."],
 "it": ["Spiega brevemente come si forma la pioggia.", "Scrivi una breve fiaba su un gatto che viaggia verso il mare.", "Quali vantaggi ha il treno rispetto all'auto? Scrivi tre paragrafi.", "Raccontami la storia della stampa."],
 "pt": ["Explique brevemente como se forma a chuva.", "Escreva um conto curto sobre um gato que viaja até o mar.", "Quais são as vantagens do trem em relação ao carro? Escreva três parágrafos.", "Conte-me a história da imprensa."],
 "pl": ["Wyjaśnij krótko, jak powstaje deszcz.", "Napisz krótką bajkę o kocie, który podróżuje nad morze.", "Jakie zalety ma pociąg w porównaniu z samochodem? Napisz trzy akapity.", "Opowiedz mi historię druku."],
 "ru": ["Кратко объясни, как образуется дождь.", "Напиши короткую сказку о коте, который едет к морю.", "Чем поезд лучше автомобиля? Напиши три абзаца.", "Расскажи историю книгопечатания."],
 "ar": ["اشرح باختصار كيف يتكون المطر.", "اكتب قصة قصيرة عن قطة تسافر إلى البحر.", "ما مزايا القطار مقارنة بالسيارة؟ اكتب ثلاث فقرات.", "احك لي تاريخ الطباعة."],
 "zh": ["请简要解释雨是如何形成的。", "写一个关于一只猫去海边旅行的短篇故事。", "与汽车相比，火车有哪些优点？请写三段。", "请讲讲印刷术的历史。"],
 "ja": ["雨がどのようにできるのか、簡単に説明してください。", "海へ旅をする猫の短い物語を書いてください。", "電車は車と比べてどんな利点がありますか。三つの段落で書いてください。", "印刷術の歴史について教えてください。"],
 "ko": ["비가 어떻게 만들어지는지 간단히 설명해 주세요.", "바다로 여행하는 고양이에 대한 짧은 이야기를 써 주세요.", "자동차에 비해 기차는 어떤 장점이 있나요? 세 문단으로 써 주세요.", "인쇄술의 역사를 들려주세요."],
}
c = Chat(); part = {"fit": slice(0, 2), "test": slice(2, 4)}[sys.argv[1]]
for q in P.values():
    for x in q[part]: print(sys.argv[2], *c.encode([{"role": "user", "content": x}], thinking=False))
