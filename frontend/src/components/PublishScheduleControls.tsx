import React,{useState} from 'react';
import {useMutation,useQueryClient} from '@tanstack/react-query';
import {apiClient} from '../api/client';
import {JobItem} from '../api/types';
import {showToast} from '../hooks/useToast';

export const PublishScheduleControls:React.FC<{job:JobItem}>=({job})=>{
  const [time,setTime]=useState('');
  const client=useQueryClient();
  const mutation=useMutation({
    mutationFn:(action:'cancel'|'reschedule')=>apiClient.post<{message:string}>(`/posts/${job.post_id}/schedule`,{
      action,...(time&&action==='reschedule'?{scheduled_at:time+':00+07:00'}:{})}),
    onSuccess:data=>{showToast(data.message,'success');client.invalidateQueries();},
    onError:(error:Error)=>showToast(error.message,'error')
  });
  if(job.schedule_owner==='scheduled_muse')return <a className="text-primary underline" href="/schedule">Quản lý lịch Muse theo đợt</a>;
  if(!job.post_id || !job.scheduled_at)return null;
  const editable=job.status==='cho_dang' && !job.publish_sent_at && job.schedule_state!=='canceled' && new Date(job.scheduled_at).getTime()-Date.now()>=15*60000;
  return <div className="rounded-xl border p-3 flex flex-col gap-2 text-sm">
    <strong>{job.schedule_state==='canceled'?'Đã hủy lịch đăng':'Lịch đăng (giờ Việt Nam)'}</strong>
    <span>{new Intl.DateTimeFormat('vi-VN',{timeZone:'Asia/Ho_Chi_Minh',dateStyle:'short',timeStyle:'short'}).format(new Date(job.scheduled_at))}</span>
    {job.status==='cho_dang' && job.error_description && <span className="text-xs text-error">{job.error_description}</span>}
    {editable&&<>
      <label className="text-xs">Giờ mới (06:45–07:30 hoặc 20:00–21:15, UTC+7)
        <input type="datetime-local" value={time} onChange={e=>setTime(e.target.value)} className="border rounded p-2 w-full"/>
      </label>
      <button disabled={mutation.isPending} onClick={()=>mutation.mutate('reschedule')} className="border rounded p-2">{time?'Đổi sang giờ đã chọn':'Chọn lại giờ trong khung trống sớm nhất'}</button>
      <button disabled={mutation.isPending} onClick={()=>mutation.mutate('cancel')} className="border rounded p-2 text-error">Hủy lịch đăng</button>
    </>}
    <span className="text-xs text-on-surface-variant">Hủy/đổi trước giờ đăng ít nhất 15 phút. Bài đã gửi Muse không được gửi lại.</span>
  </div>;
};
