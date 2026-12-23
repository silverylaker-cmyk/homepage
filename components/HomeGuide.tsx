"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { BodyExplorer } from "@/components/BodyExplorer";
import { Icon } from "@/components/Icon";
import { guideExamples, guideTopics, matchQuestion, type GuideResult, type RegionId } from "@/data/guide";
import { cares, type CareId } from "@/data/site";

const regionNames: Record<RegionId, string> = { ear: "귀", nose: "코", mouth: "입", throat: "목" };

// 첫 화면 질문 입력창과 그 아래 얼굴 모형을 함께 그립니다.
// 답변이 나오면 얼굴 모형의 같은 부위가 선택되도록 상태를 여기서 공유합니다.
export function HomeGuide() {
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState<{ question: string; result: GuideResult } | null>(null);
  const [region, setRegion] = useState<RegionId | null>(null);

  const ask = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    const result = matchQuestion(trimmed);
    setAsked({ question: trimmed, result });
    if (result.kind === "topic" && result.region) setRegion(result.region);
    setQuestion("");
  };
  const onSubmit = (event: FormEvent<HTMLFormElement>) => { event.preventDefault(); ask(question); };

  return <>
    <section className="home-hero shell" aria-labelledby="hero-title">
      <div className="hero-card">
        <p className="pill-label"><span className="tone-dot" aria-hidden="true" />귀·코·목 건강 정보</p>
        <h1 id="hero-title">귀·코·목,<br />무엇이 궁금하세요?</h1>
        <p className="hero-sub">불편한 점을 적으면 맞는 안내를 찾아 드려요.</p>
        <form className="ask-box" role="search" aria-label="궁금한 점 질문하기" onSubmit={onSubmit}>
          <Icon name="search" size={20} className="ask-icon" />
          <label htmlFor="ask-input" className="sr-only">궁금한 증상이나 질문</label>
          <input id="ask-input" type="text" value={question} onChange={event => setQuestion(event.target.value)} placeholder="예: 코막힘이 3주째 계속돼요" maxLength={200} autoComplete="off" enterKeyHint="send" />
          <button type="submit" aria-label="질문 보내기" disabled={!question.trim()}><Icon name="arrow" size={20} /></button>
        </form>
        <div className="ask-examples" role="group" aria-label="예시 질문">
          {guideExamples.map(example => <button key={example} type="button" onClick={() => ask(example)}>{example}</button>)}
        </div>
        <div className="ask-answer" aria-live="polite">{asked && <GuideAnswer question={asked.question} result={asked.result} />}</div>
        <p className="ask-note">일반 안내이며 진단이 아닙니다. 입력한 내용은 저장되지 않습니다. 숨쉬기 어렵거나 피가 멈추지 않으면 119에 연락하세요.</p>
      </div>
    </section>
    <section id="explore" className="home-section shell" aria-labelledby="explore-title">
      <div className="section-head"><div><h2 id="explore-title">부위로 찾기</h2><p>그림에서 불편한 곳을 눌러 보세요.</p></div></div>
      <BodyExplorer selected={region} onSelect={setRegion} />
    </section>
  </>;
}

function Bubble({ children }: { children: string }) {
  return <p className="chat-bubble user"><span className="sr-only">내 질문: </span>{children}</p>;
}

function GuideAnswer({ question, result }: { question: string; result: GuideResult }) {
  if (result.kind === "emergency") return <div className="chat-thread">
    <Bubble>{question}</Bubble>
    <div className="answer-card urgent"><p className="tone-label tone-orange"><span className="tone-dot" aria-hidden="true" />급한 증상</p>
      <h2>지금 바로 119에 연락하세요.</h2>
      <p>숨쉬기 어렵거나 피가 멈추지 않는 등 급한 증상은 홈페이지 안내를 기다리지 말고 119나 가까운 응급실을 이용하세요.</p>
    </div>
  </div>;
  if (result.kind === "urgent") return <div className="chat-thread">
    <Bubble>{question}</Bubble>
    <div className="answer-card urgent"><p className="tone-label tone-orange"><span className="tone-dot" aria-hidden="true" />서둘러 확인</p>
      <h2>가능한 빨리 진료를 받으세요.</h2>
      <p>갑자기 한쪽 귀가 안 들리거나 얼굴 한쪽이 움직이지 않으면 서둘러 이비인후과 진료를 받으세요. 진료 시간이 아니면 응급실을 이용하세요.</p>
    </div>
  </div>;
  if (result.kind === "none") return <div className="chat-thread">
    <Bubble>{question}</Bubble>
    <div className="answer-card"><h2>맞는 안내를 찾지 못했어요.</h2>
      <p>예시 질문을 누르거나, 아래 그림에서 불편한 부위를 골라 보세요.</p>
      <div className="answer-links"><a className="chip-link" href="#explore">그림에서 고르기</a></div>
    </div>
  </div>;
  const topic = guideTopics[result.topic];
  const care = result.topic in cares ? cares[result.topic as CareId] : null;
  return <div className="chat-thread">
    <Bubble>{question}</Bubble>
    <div className={`answer-card ${care ? `tone-${care.tone}` : ""}`}>
      {care && <p className="tone-label"><span className="tone-dot" aria-hidden="true" />{care.area} · {care.title}</p>}
      <h2>{topic.label}</h2>
      <p>{topic.answer}</p>
      <div className="answer-links">
        {topic.link && <Link className="chip-link primary" href={topic.link.href}>{topic.link.label}<Icon name="chevron" size={16} /></Link>}
        {result.region && <a className="chip-link" href="#explore">그림에서 {regionNames[result.region]} 보기</a>}
      </div>
    </div>
  </div>;
}
