// 병원 운영 정보입니다. 서버에서 만드는 페이지에서만 가져다 씁니다(브라우저용 코드에 넣지 않음).
import type { Entry } from "./site";
import type { WeeklyHours } from "./schedule";

export const clinic = {
  name: null as string | null,
  station: null as string | null,
  bookingUrl: null as string | null,
  address: null as string | null,
  phone: null as string | null,
  mapUrl: null as string | null,
  businessName: null as string | null,
  representative: null as string | null,
  registrationNumber: null as string | null,
};

export const schedule = {
  timezone: "Asia/Seoul",
  updatedAt: null as string | null,
  // 운영 시간과 예외일이 확인되기 전에는 상태를 계산하지 않습니다.
  weekly: null as WeeklyHours | null,
  exceptions: {} as Record<string, { closed: boolean; open?: string; close?: string; note?: string }>,
};

export type Fee = { category: string; code: string; name: string; price: string; note?: string; updatedAt: string };
export const fees: Fee[] = [];

// Static export requires a generated route for each dynamic template. These
// unpublished records generate only an unlinked 404 until approved content exists.
export const notices: Entry[] = [{ slug: "draft", title: "", date: "", body: [], published: false }];

export const clinicFaqs = [
  { question: "예약은 어떻게 하나요?", answer: "네이버 예약을 사용할 예정입니다. 예약 주소가 확인되면 이곳에서 바로 연결할 수 있습니다." },
  { question: "진료 시간은 어디서 확인할 수 있나요?", answer: "진료 시간과 휴진 일정은 확정 후 이용안내에 게시합니다." },
];
