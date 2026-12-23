"use client";

import Link from "next/link";
import { useState } from "react";
import { Icon } from "@/components/Icon";
import { cares, type CareId, type Tone } from "@/data/site";

import type { RegionId } from "@/data/guide";

const regions: { id: RegionId; label: string; ask: string; title: string; hint: string; care: CareId; tone: Tone; x: number; y: number }[] = [
  { id: "ear", label: "귀", ask: "귀가 불편해요", title: "귀 증상", hint: "듣기·귀울림", care: "hearing-tinnitus", tone: "sky", x: 24, y: 37 },
  { id: "nose", label: "코", ask: "코가 불편해요", title: "코 증상", hint: "코막힘·콧물", care: "rhinitis", tone: "green", x: 56, y: 41 },
  { id: "mouth", label: "입", ask: "입이 불편해요", title: "입·목 부위", hint: "입안 상처", care: "head-neck-cancer", tone: "orange", x: 63, y: 56 },
  { id: "throat", label: "목", ask: "목이 불편해요", title: "목 부위", hint: "혹·쉰 목소리", care: "head-neck-cancer", tone: "orange", x: 45, y: 75 },
];

const toneFill: Record<Tone, string> = { green: "#17463C", sky: "#3a9fd3", orange: "#E5552B" };

// selected·onSelect를 넘기면 첫 화면 질문 입력창과 선택 상태를 함께 씁니다.
export function BodyExplorer({ selected: controlled, onSelect }: { selected?: RegionId | null; onSelect?: (region: RegionId | null) => void } = {}) {
  const [own, setOwn] = useState<RegionId | null>(null);
  const selected = controlled === undefined ? own : controlled;
  const setSelected = (region: RegionId | null) => { if (controlled === undefined) setOwn(region); onSelect?.(region); };
  // 좁은 화면에서는 답변이 그림 아래에 있으므로, 직접 눌렀을 때 답변이 보이게 내립니다.
  const choose = (region: RegionId) => {
    setSelected(region);
    if (window.matchMedia("(max-width: 1020px)").matches) {
      const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      requestAnimationFrame(() => document.getElementById("region-panel")?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" }));
    }
  };
  const current = regions.find(region => region.id === selected);
  const care = current ? cares[current.care] : null;
  return <div className="explorer-grid">
    <div className="explorer-art">
      <div className="head-stage" role="group" aria-label="머리와 목 그림에서 부위 선택">
        <div className="head-circle" aria-hidden="true" />
        <svg viewBox="0 0 420 450" role="img" aria-label="귀, 코, 입, 목이 표시된 머리와 목 그림" className="head-illustration">
          <path d="M15 449c27-65 83-87 139-93l27-50 89-7 20 60c64 7 101 36 116 90" fill="#eef3f1" stroke="#17463C" strokeWidth="2" />
          <path d="M128 146C117 81 157 35 222 31c66-3 104 39 104 104 0 28-5 56-19 91-10 28-18 49-43 71l1 22c-12 13-50 19-79 4l-6-30c-27-30-38-64-43-96-19-12-26-31-9-51Z" fill="#fff" stroke="#17463C" strokeWidth="2.2" />
          <path d="M128 150c-8-56 21-113 88-119 44-4 83 18 99 56-30-23-62-20-91-9-30 11-56 17-75 15-3 21-8 42-21 57Z" fill="#d9e5e1" />
          <path d="M128 146c-17-14-29 0-26 27 2 24 16 42 32 41l13-17" fill="#fff" stroke="#17463C" strokeWidth="2.2" />
          <path d="M125 165c-12-8-14 9-7 21m8-8c13-7 8 18 1 24" fill="none" stroke="#6b7d78" strokeWidth="1.8" />
          <path d="M191 156c15-10 34-9 47-2m35-2c12-6 25-5 37 1" fill="none" stroke="#17463C" strokeWidth="2" strokeLinecap="round" />
          <path d="M197 169c8 6 19 7 29 0m54-2c9 5 18 4 24-1" fill="none" stroke="#17463C" strokeWidth="2" strokeLinecap="round" />
          <path d="M252 171c-4 22-13 34-12 47 6 5 17 7 26 2" fill="none" stroke="#6b7d78" strokeWidth="2" strokeLinecap="round" />
          <path d="M224 248c11-6 27-9 38-5 9 3 17 5 24 3m-56 10c19 5 38 4 55-1" fill="none" stroke="#6b7d78" strokeWidth="2" strokeLinecap="round" />
          <path d="M185 322c22 24 67 25 83 0m-106 32c15 26 58 47 86 49m38-45c-12 18-25 29-37 45" fill="none" stroke="#9aaaa5" strokeWidth="1.5" />
          {regions.map(region => <circle key={region.id} cx={region.x * 4.2} cy={region.y * 4.5} r="24" fill={toneFill[region.tone]} opacity={selected === region.id ? ".18" : "0"} />)}
        </svg>
        {regions.map(region => <button key={region.id} className={`art-marker tone-${region.tone} ${selected === region.id ? "active" : ""}`} style={{ left: `${region.x}%`, top: `${region.y}%` }} type="button" aria-label={`${region.label} 선택`} aria-pressed={selected === region.id} aria-controls="region-panel" onClick={() => choose(region.id)}><span className="tone-dot" aria-hidden="true" /><span className="marker-label">{region.label}</span></button>)}
      </div>
      <div className="region-choices" role="group" aria-label="부위 이름으로 선택">{regions.map(region => <button key={region.id} type="button" aria-pressed={selected === region.id} aria-controls="region-panel" onClick={() => choose(region.id)} className={`region-chip tone-${region.tone} ${selected === region.id ? "active" : ""}`}><span className="tone-dot" aria-hidden="true" /><span className="chip-name">{region.label}</span><span className="chip-hint" aria-hidden="true">{region.hint}</span></button>)}</div>
    </div>
    <div className="explorer-result" id="region-panel">
      <div aria-live="polite" className="sr-only">{current && care ? `${current.label} 선택, ${current.title}. 관련 안내: ${care.title}` : "궁금한 부위를 선택해 주세요"}</div>
      <div className="chat-thread">
        {current && care ? <>
          <p className="chat-bubble user"><span className="sr-only">선택: </span>{current.ask}</p>
          <div className={`answer-card tone-${current.tone}`}>
            <p className="tone-label"><span className="tone-dot" aria-hidden="true" />{current.label} · {care.title}</p>
            <h3>{current.title}</h3>
            <p>{care.summary}</p>
            <div className="answer-links">
              <Link className="chip-link primary" href={care.path}>{care.title} 자세히 보기<Icon name="chevron" size={16} /></Link>
              <button type="button" className="chip-link" onClick={() => setSelected(null)}>선택 초기화</button>
            </div>
          </div>
        </> : <div className="answer-card">
          <h3>궁금한 부위를<br />선택해 주세요.</h3>
          <p>그림의 표시나 아래 부위 이름을 누르면 관련 안내를 보여 드려요.</p>
          <div className="result-default-links">{Object.values(cares).map(item => <Link key={item.path} href={item.path} className={`tone-${item.tone}`}><span className="tone-dot" aria-hidden="true" />{item.title}<Icon name="chevron" size={16} /></Link>)}</div>
        </div>}
      </div>
      <p className="explorer-disclaimer">부위 선택은 관련 안내를 찾기 위한 기능이며 진단이 아닙니다.</p>
    </div>
  </div>;
}
