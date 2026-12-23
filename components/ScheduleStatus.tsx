"use client";

import { useEffect, useState } from "react";
import { getScheduleStatus, type ScheduleData, type ScheduleState } from "@/data/schedule";

// 문구는 서버 페이지(app/visit)에서 넘겨받습니다. 개원 전에는 병원 문구가 브라우저용 코드에 들어가지 않게 하기 위함입니다.
export function ScheduleStatus({ schedule, labels, note }: { schedule: ScheduleData; labels: Record<ScheduleState, string>; note: string }) {
  const [state, setState] = useState<ScheduleState | null>(null);
  useEffect(() => {
    const update = () => setState(getScheduleStatus(new Date(), schedule));
    const first = window.setTimeout(update, 0);
    const interval = window.setInterval(update, 60_000);
    return () => { window.clearTimeout(first); window.clearInterval(interval); };
  }, [schedule]);
  return state && <p className="schedule-status">{labels[state]} <small>{note}</small></p>;
}
