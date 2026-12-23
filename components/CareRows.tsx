import Link from "next/link";
import { Icon } from "@/components/Icon";
import { careList } from "@/data/site";

// 분야마다 색 라벨을 단 흰 카드 타일입니다.
export function CareRows({ showSummary = false }: { showSummary?: boolean }) {
  return <div className="care-tiles">{careList.map(care => <Link href={care.path} className={`care-tile tone-${care.tone}`} key={care.path}>
    <span className="tile-top"><span className="tone-label"><span className="tone-dot" aria-hidden="true" />{care.area}</span><Icon name="chevron" size={18} className="tile-chevron" /></span>
    <span className="tile-title">{care.title}</span>
    <span className="tile-subtitle">{care.subtitle}</span>
    {showSummary && <span className="tile-summary">{care.summary}</span>}
  </Link>)}</div>;
}
