import Link from "next/link";
import { EmptyState } from "@/components/EmptyState";
import { PageIntro } from "@/components/PageIntro";

export default function NotFound() {
  return <><PageIntro title="페이지를 찾을 수 없어요" /><section className="content-section shell"><EmptyState icon="search" title="주소를 다시 확인해 주세요.">찾는 페이지가 없거나 아직 공개되지 않았습니다.</EmptyState><p className="not-found-links"><Link href="/" className="text-link">홈으로</Link><Link href="/care" className="text-link">증상·질환 보기</Link></p></section></>;
}
