import { PageIntro } from "@/components/PageIntro";
import { CareRows } from "@/components/CareRows";

import { site } from "@/data/site";

export const metadata = { title: site.clinicOpen ? "진료안내" : "증상·질환" };

export default function CarePage() { return <><PageIntro eyebrow="EAR · NOSE · THROAT" title={site.clinicOpen ? "진료안내" : "증상·질환"} description="귀·코·목의 불편함을 살펴보고, 관련 안내로 이동하세요." /><section className="content-section shell"><CareRows /><p className="care-note">암 안내는 머리·목 부위의 암과 종양(두경부 종양)에 관한 내용입니다. </p></section></>; }
