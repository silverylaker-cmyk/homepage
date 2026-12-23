"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { BodyExplorer } from "@/components/BodyExplorer";
import { guideExamples, guideTopics, matchQuestion, type GuideResult, type RegionId } from "@/data/guide";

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
    <section className="hero shell">
      <div className="hero-inner">
        <div className="hero-copy">
          <p className="eyebrow"><span className="tiny-star" aria-hidden="true">✳</span> 귀코목 알지 · 귀·코·목 건강 정보</p>
          <h1>귀·코·목,<br /><em>무엇이 궁금하세요?</em></h1>
          <form className="ask-box" role="search" aria-label="궁금한 점 질문하기" onSubmit={onSubmit}>
            <label htmlFor="ask-input" className="sr-only">궁금한 증상이나 질문</label>
            <input id="ask-input" type="text" value={question} onChange={event => setQuestion(event.target.value)} placeholder="예: 코막힘이 3주째 계속돼요" maxLength={200} autoComplete="off" enterKeyHint="send" />
            <button type="submit" aria-label="질문 보내기" disabled={!question.trim()}><span aria-hidden="true">↑</span></button>
          </form>
          <div className="ask-examples" role="group" aria-label="예시 질문">
            {guideExamples.map(example => <button key={example} type="button" onClick={() => ask(example)}>{example}</button>)}
          </div>
          <p className="ask-note">일반 안내이며 진단이 아닙니다. 입력한 내용은 저장되지 않습니다. 숨쉬기 어렵거나 피가 멈추지 않으면 119에 연락하세요.</p>
          <div className="ask-answer" aria-live="polite">{asked && <GuideAnswer question={asked.question} result={asked.result} />}</div>
        </div>
        <div className="hero-art" aria-hidden="true"><div className="hero-art-ring ring-one" /><div className="hero-art-ring ring-two" /><div className="hero-art-ring ring-three" /><div className="hero-art-center">알<span>지</span></div><span className="art-caption">HEAR · BREATHE · SPEAK</span></div>
      </div>
      <div className="hero-bottom"><span>귀 / 코 / 목</span><span>만성·알레르기 비염　/　난청·이명　/　암</span><span>SCROLL TO EXPLORE ↓</span></div>
    </section>
    <section id="explore" className="explore-section section-pad"><div className="shell"><div className="section-heading"><div><p className="eyebrow">EXPLORE CARE <span>01 / 04</span></p><h2>어디가<br /><em>불편하신가요?</em></h2></div><p>머리·목 그림의 부위를 선택하면<br />관련 진료 안내를 볼 수 있습니다.</p></div><BodyExplorer selected={region} onSelect={setRegion} /></div></section>
  </>;
}

function GuideAnswer({ question, result }: { question: string; result: GuideResult }) {
  if (result.kind === "emergency") return <div className="answer-card urgent">
    <p className="answer-question">“{question}”</p>
    <h2>지금 바로 119에 연락하세요.</h2>
    <p>숨쉬기 어렵거나 피가 멈추지 않는 등 급한 증상은 홈페이지 안내를 기다리지 말고 119나 가까운 응급실을 이용하세요.</p>
  </div>;
  if (result.kind === "urgent") return <div className="answer-card urgent">
    <p className="answer-question">“{question}”</p>
    <h2>가능한 빨리 진료를 받으세요.</h2>
    <p>갑자기 한쪽 귀가 안 들리거나 얼굴 한쪽이 움직이지 않으면 서둘러 이비인후과 진료를 받으세요. 진료 시간이 아니면 응급실을 이용하세요.</p>
  </div>;
  if (result.kind === "none") return <div className="answer-card">
    <p className="answer-question">“{question}”</p>
    <h2>맞는 안내를 찾지 못했어요.</h2>
    <p>예시 질문을 누르거나, 아래 그림에서 불편한 부위를 골라 보세요.</p>
    <a className="text-link" href="#explore">그림에서 고르기 <span aria-hidden="true">↓</span></a>
  </div>;
  const topic = guideTopics[result.topic];
  return <div className="answer-card">
    <p className="answer-question">“{question}”</p>
    <h2>{topic.label}</h2>
    <p>{topic.answer}</p>
    <div className="answer-links">
      {topic.link && <Link className="text-link" href={topic.link.href}>{topic.link.label} <span aria-hidden="true">↗</span></Link>}
      {result.region && <a className="text-link" href="#explore">그림에서 {regionNames[result.region]} 보기 <span aria-hidden="true">↓</span></a>}
    </div>
  </div>;
}
