import React, { useEffect, useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { apiClient } from '../api/client';
import { useProfiles } from '../api/hooks/useProfiles';
import { showToast } from '../hooks/useToast';
import { getVideoStatusMeta } from '../lib/status';
import type { VideoStatus } from '../api/types';

type Config = {
  publish_mode: 'app'|'manual'|'scheduled_muse'; schedule_enabled:boolean;
  windows:{name:string;start:string;end:string;capacity:number}[];
  handoff_every_days:number;batch_anchor_date:string;handoff_time:string;
  partial_batch_policy:'partial'|'wait';min_lead_minutes:number;cancel_cutoff_min:number;
  page_name:string;ai_label:boolean;verify_after_min:number;late_tolerance_min:number;
};
type Run = {id:number;status:string;step:number;summary?:Record<string,number>};
type View = {current:Config;draft:Config|null;revision:number;chat_url:string|null;running:Run|null};
type Preview = {config:Config;counts:Record<string,number>;capacity:number;warning:string;items:{post_id:number;video_name:string;action:string;status:VideoStatus;scheduled_at:string|null}[]};
type Entry = {id:number;post_id?:number;video_id?:number;generation?:number;status:string;post_status?:VideoStatus;planned_at?:string;scheduled_at?:string;window_name?:string;muse_video_name?:string;error_message?:string;muse_schedule_url?:string;muse_schedule_id?:string};
type Calendar = {batches:{id:number;version:number;status:string;period_start:string;period_end:string;profile_name:string;slots:Entry[]}[];waiting:Entry[];alerts:{created_at:string;message:string}[]};
const format = (value?:string|null) => value ? new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'}).format(new Date(value)) : 'Chưa có giờ';
const inputClass='border border-outline-variant/40 rounded-lg px-3 py-2 bg-white w-full';
const buttonClass='rounded-lg px-4 py-2 border border-outline-variant/40 disabled:opacity-50';
const steps=['Khóa xếp lịch','Đối chiếu Muse','Phân loại bài','Hủy lịch cũ','Tính lịch mới','Giao lịch mới','Hoàn tất'];

export const ScheduleWorkspace:React.FC<{settings?:boolean}> = ({settings=false}) => {
  const profiles=useProfiles(); const cache=useQueryClient();
  const [pid,setPid]=useState<number>(0);const [form,setForm]=useState<Config|null>(null);
  const [preview,setPreview]=useState<Preview|null>(null);const [runId,setRunId]=useState<number|null>(null);
  const revision=useRef<string>();
  const [busy,setBusy]=useState(false);const [cancelPreview,setCancelPreview]=useState(false);
  useEffect(()=>{if(!pid && profiles.data?.length)setPid(profiles.data[0].id);},[profiles.data,pid]);
  const view=useQuery({queryKey:['schedule-config',pid],queryFn:()=>apiClient.get<View>(`/profiles/${pid}/schedule-config`),enabled:pid>0,refetchInterval:5000});
  const calendar=useQuery({queryKey:['schedule',pid],queryFn:()=>apiClient.get<Calendar>(`/schedule?profile_id=${pid}`),enabled:pid>0,refetchInterval:5000});
  const run=useQuery({queryKey:['schedule-run',runId],queryFn:()=>apiClient.get<Run>(`/schedule/runs/${runId}`),enabled:!!runId,refetchInterval:3000});
  useEffect(()=>{setForm(null);setPreview(null);setRunId(null);setCancelPreview(false);},[pid]);
  useEffect(()=>{if(view.data&&!form)setForm(view.data.draft||view.data.current);if(view.data?.running)setRunId(view.data.running.id);},[view.data,form]);
  useEffect(()=>{const key=`${pid}:${view.data?.revision}`;if(view.data&&revision.current!==key){revision.current=key;setForm(view.data.draft||view.data.current);}},[pid,view.data]);
  const active=run.data?.status==='running'||!!view.data?.running;
  const refresh=async()=>{await cache.invalidateQueries({queryKey:['schedule-config',pid]});await cache.invalidateQueries({queryKey:['schedule',pid]});await cache.invalidateQueries({queryKey:['jobs']});};
  const act=async(fn:()=>Promise<void>)=>{setBusy(true);try{await fn();await refresh();}catch(error){showToast(error instanceof Error?error.message:'Không xử lý được lịch.','error');}finally{setBusy(false);}};
  const change=<K extends keyof Config>(key:K,value:Config[K])=>{setForm(f=>f?{...f,[key]:value}:f);setPreview(null);};
  const savePreview=(cancel=false)=>act(async()=>{
    if(!form)return;
    const saved=await apiClient.put<View>(`/profiles/${pid}/schedule-config`,form);
    setForm(saved.draft||saved.current);
    const result=await apiClient.post<Preview>(`/profiles/${pid}/schedule/preview`);
    setPreview(result);setCancelPreview(cancel);
  });
  const apply=()=>act(async()=>{
    const result=await apiClient.post<{run_id:number}>(`/profiles/${pid}/schedule/${cancelPreview?'cancel-all':'apply'}`,{confirm:true});
    setRunId(result.run_id);setPreview(null);showToast('Đã bắt đầu đối chiếu và áp dụng lịch.','success');
  });
  return <div className="flex flex-col gap-5 text-sm">
    <div className="flex flex-wrap gap-3 items-center"><label className="font-semibold">Hồ sơ kênh</label><select className={inputClass+' max-w-sm'} value={pid} onChange={e=>setPid(Number(e.target.value))}>{profiles.data?.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select>{settings?<Link to="/schedule" className="text-primary underline">Xem lịch đăng</Link>:<Link to="/settings" className="text-primary underline">Cấu hình lịch</Link>}</div>
    {view.data?.chat_url&&<a href={view.data.chat_url} target="_blank" rel="noreferrer" className="text-primary underline">Mở chat điều phối lịch Muse</a>}
    {view.data?.draft&&<p className="rounded-lg p-3 bg-amber-50 text-amber-800">Có bản nháp chưa áp dụng; lịch hiện hành vẫn theo phiên bản {view.data.revision}.</p>}
    {(view.isError||calendar.isError)&&<p className="text-red-600">Không tải được lịch. <button onClick={()=>refresh()} className="underline">Thử lại</button></p>}
    {settings&&form&&<fieldset disabled={busy||active} className="border rounded-xl p-5 flex flex-col gap-4 disabled:opacity-70">
      <p>Mặc định một đợt gồm 3 ngày, 2 video/ngày. App chọn giờ ngẫu nhiên trong khung và lưu một lần. Muse nhận toàn bộ đợt bằng <strong>một prompt</strong>.</p>
      <p className="text-amber-700">Khả năng Muse tự đăng khi máy tắt cần được kiểm chứng bằng đợt thử thực tế. App chỉ ghi nhận lịch khi Muse trả xác nhận hợp lệ.</p>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <label>Chế độ đăng<select className={inputClass} value={form.publish_mode} onChange={e=>change('publish_mode',e.target.value as Config['publish_mode'])}><option value="app">App tự đăng theo lịch (máy cần bật)</option><option value="scheduled_muse">Giao lịch theo đợt cho Muse</option><option value="manual">Chỉ xếp lịch trong app</option></select></label>
        <label>Trang đích<input className={inputClass} value={form.page_name} onChange={e=>change('page_name',e.target.value)}/></label>
        <label>Số ngày mỗi đợt<input className={inputClass} type="number" min={1} max={7} value={form.handoff_every_days} onChange={e=>change('handoff_every_days',Number(e.target.value))}/></label>
        <label>Ngày bắt đầu chu kỳ (VN)<input className={inputClass} type="date" value={form.batch_anchor_date} onChange={e=>change('batch_anchor_date',e.target.value)}/></label>
        <label>Giờ giao đợt (ngày trước khi bắt đầu)<input className={inputClass} type="time" value={form.handoff_time} onChange={e=>change('handoff_time',e.target.value)}/></label>
        <label>Khi chưa đủ video<select className={inputClass} value={form.partial_batch_policy} onChange={e=>change('partial_batch_policy',e.target.value as Config['partial_batch_policy'])}><option value="partial">Giao số đang có; bổ sung video mới sau</option><option value="wait">Chờ đủ số video của đợt</option></select></label>
      </div>
      <div><h4 className="font-semibold mb-2">Khung giờ đăng — giờ Việt Nam</h4>{form.windows.map((window,index)=><div key={index} className="flex flex-wrap gap-2 items-center mb-2"><input aria-label="Tên khung" className={inputClass+' max-w-40'} value={window.name} onChange={e=>change('windows',form.windows.map((w,i)=>i===index?{...w,name:e.target.value}:w))}/><input aria-label="Bắt đầu" type="time" className={inputClass+' max-w-36'} value={window.start} onChange={e=>change('windows',form.windows.map((w,i)=>i===index?{...w,start:e.target.value}:w))}/><span>đến</span><input aria-label="Kết thúc" type="time" className={inputClass+' max-w-36'} value={window.end} onChange={e=>change('windows',form.windows.map((w,i)=>i===index?{...w,end:e.target.value}:w))}/><span>1 video</span><button className={buttonClass} disabled={form.windows.length<=1} onClick={()=>change('windows',form.windows.filter((_,i)=>i!==index))}>Xóa</button></div>)}<button className={buttonClass} onClick={()=>change('windows',[...form.windows,{name:`Khung ${form.windows.length+1}`,start:'12:00',end:'13:00',capacity:1}])}>Thêm khung giờ</button><p className="mt-2 text-on-surface-variant">{form.windows.length} video/ngày · {form.handoff_every_days*form.windows.length} video/đợt. Giờ từng video tự chọn, không nhập tay.</p></div>
      <details><summary className="cursor-pointer font-semibold">Cấu hình thời gian nâng cao</summary><div className="grid grid-cols-2 gap-3 mt-3">{([['min_lead_minutes','Thời gian chuẩn bị tối thiểu'],['cancel_cutoff_min','Ngừng hủy trước giờ đăng'],['verify_after_min','Kiểm tra sau giờ đăng'],['late_tolerance_min','Ngưỡng cảnh báo trễ']] as const).map(([key,label])=><label key={key}>{label} (phút)<input type="number" min={1} className={inputClass} value={form[key]} onChange={e=>change(key,Number(e.target.value))}/></label>)}</div></details>
      <div className="flex flex-wrap gap-5"><label><input type="checkbox" checked={form.schedule_enabled} onChange={e=>change('schedule_enabled',e.target.checked)}/> Bật lịch đăng</label><label><input type="checkbox" checked={form.ai_label} onChange={e=>change('ai_label',e.target.checked)}/> Bật nhãn AI</label></div>
      <p>Thay đổi được lưu thành bản nháp. Khi áp dụng, app đối chiếu và hủy lịch cũ có thể hủy trước khi giao lịch mới. Bài đã đăng, sát giờ hoặc chưa rõ kết quả được giữ/khóa.</p>
      <div className="flex gap-3"><button className={buttonClass+' bg-primary text-white'} onClick={()=>savePreview()}>Lưu & xem trước thay đổi</button><button className={buttonClass+' text-red-700'} onClick={()=>savePreview(true)}>Xem trước hủy toàn bộ lịch</button></div>
    </fieldset>}
    {preview&&<section className="border border-amber-300 bg-amber-50 rounded-xl p-4 flex flex-col gap-3"><h3 className="font-bold">{cancelPreview?'Hủy lịch và tắt giao đợt':'Xem trước áp dụng lịch mới'}</h3><p>{preview.warning}</p><p>Giữ {preview.counts.keep} · Hủy trước khi xếp lại {preview.counts.cancel} · Xếp lại {preview.counts.reassign} · Khóa {preview.counts.lock} · Bỏ qua {preview.counts.ignore}</p><div className="max-h-60 overflow-auto">{preview.items.map(item=><p key={item.post_id}>#{item.post_id} · {item.video_name} · {format(item.scheduled_at)} · {({keep:'Giữ',cancel:'Hủy lịch cũ',reassign:'Xếp lại',lock:'Khóa',ignore:'Bỏ qua'} as Record<string,string>)[item.action]}</p>)}</div><button disabled={busy||active} className={buttonClass+' bg-primary text-white self-start'} onClick={apply}>Xác nhận {cancelPreview?'hủy lịch':'áp dụng lịch'}</button></section>}
    {(run.data||view.data?.running)&&<section className="border rounded-xl p-4"><h3 className="font-semibold">Tiến trình #{run.data?.id||view.data?.running?.id}</h3><p>{steps[(run.data?.step||view.data?.running?.step||1)-1]} · {run.data?.status||'running'}</p>{run.data?.summary&&<p>{Object.entries(run.data.summary).map(([key,value])=>`${key}: ${value}`).join(' · ')}</p>}</section>}
    {!settings&&<>
      {!!calendar.data?.alerts.length&&<details className="border border-amber-300 p-3 rounded-lg"><summary>Cảnh báo lịch ({calendar.data.alerts.length})</summary>{calendar.data.alerts.map((alert,i)=><p key={i} className="mt-2">{format(alert.created_at)} · {alert.message}</p>)}</details>}
      <p>Giờ bên dưới là giờ Việt Nam. Video chưa có xác nhận từ Muse sẽ bị khóa; app không gửi lại yêu cầu đó.</p>
      {calendar.data?.batches.map(batch=><section key={batch.id} className="border rounded-xl p-4"><h3 className="font-semibold">Đợt #{batch.id} · phiên bản {batch.version} · {batch.period_start} – {batch.period_end} · {batch.status}</h3><div className="overflow-auto"><table className="w-full mt-3 text-left"><thead><tr><th className="p-2">Giờ đăng</th><th>Video</th><th>Trạng thái</th></tr></thead><tbody>{batch.slots.map(slot=><tr key={slot.id} className="border-t"><td className="p-2 whitespace-nowrap">{format(slot.planned_at)}<br/>{slot.window_name}</td><td>{slot.muse_video_name||'Chưa có video'}{slot.video_id&&<small className="block">v{slot.video_id}:g{slot.generation}</small>}</td><td>{slot.status==='retired'?'Lịch cũ đã bỏ':slot.post_status?getVideoStatusMeta(slot.post_status).label:'Khung trống'}{slot.muse_schedule_url&&<a href={slot.muse_schedule_url} target="_blank" rel="noreferrer" className="block text-primary underline text-xs">Mở lịch trên Meta</a>}</td></tr>)}</tbody></table></div></section>)}
      <h3 className="font-semibold">Bài chờ / cần xử lý</h3>
      {calendar.data?.waiting.map(post=><ResolveRow key={post.id} post={post} onRefresh={refresh}/>)}
      {!calendar.data?.batches.length&&!calendar.data?.waiting.length&&<p>Chưa có đợt lịch Muse. Chọn chế độ và áp dụng tại Cài đặt → Lịch đăng.</p>}
    </>}
  </div>;
};

const ResolveRow:React.FC<{post:Entry;onRefresh:()=>Promise<void>}> = ({post,onRefresh})=>{
  const [choice,setChoice]=useState('cancelled');const [url,setUrl]=useState('');const [scheduleId,setScheduleId]=useState(post.muse_schedule_id||'');const [busy,setBusy]=useState(false);
  const locked=['dang_chua_ro','huy_chua_ro','da_len_lich'].includes(post.status);
  const resolve=async()=>{setBusy(true);try{await apiClient.post(`/posts/${post.id}/resolve`,{resolution:choice,post_url:url||undefined,generation:post.generation,schedule_id:scheduleId||undefined});await onRefresh();showToast('Đã lưu kết quả đối chiếu.','success');}catch(e){showToast(e instanceof Error?e.message:'Không lưu được.','error');}finally{setBusy(false);}};
  return <section className="border rounded-xl p-3"><strong>#{post.id} · {post.muse_video_name}</strong><p>{getVideoStatusMeta(post.status as VideoStatus).label} · {format(post.scheduled_at)}</p>{post.error_message&&<p className="text-amber-700">{post.error_message}</p>}{locked&&<div className="mt-3 flex flex-wrap gap-2 items-center"><span>Đã kiểm tra trên Muse:</span><select className={inputClass+' max-w-xs'} value={choice} onChange={e=>setChoice(e.target.value)}><option value="cancelled">Đã hủy / không còn lịch</option><option value="posted">Đã đăng</option><option value="still_scheduled">Vẫn đang có lịch</option></select>{choice==='still_scheduled'&&<input placeholder="schedule_id đã kiểm tra trên Muse" className={inputClass+' max-w-xs'} value={scheduleId} onChange={e=>setScheduleId(e.target.value)}/>} {choice==='posted'&&<input placeholder="URL bài Facebook" className={inputClass+' max-w-sm'} value={url} onChange={e=>setUrl(e.target.value)}/>}<button disabled={busy} className={buttonClass} onClick={resolve}>Lưu xác nhận thủ công</button></div>}</section>;
};
