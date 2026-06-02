import React, { useState, useEffect } from 'react';
import { Activity, CheckCircle, XCircle, Clock, AlertCircle, RotateCw } from 'lucide-react';
import api from '../api/client';

function JobMonitor() {
  const [jobs, setJobs] = useState([]);
  const [filter, setFilter] = useState('all');

  useEffect(() => {
    loadJobs();
    const interval = setInterval(loadJobs, 5000);
    return () => clearInterval(interval);
  }, []);

  const loadJobs = async () => {
    try {
      const status = filter === 'all' ? undefined : filter;
      const res = await api.get('/jobs/', { params: status ? { status } : {} });
      setJobs(res.data || []);
    } catch (e) {
      console.error(e);
    }
  };

  const cancelJob = async (id) => {
    try {
      await api.post(`/jobs/${id}/cancel`);
      loadJobs();
    } catch (e) {
      console.error(e);
    }
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed': return <CheckCircle className="h-5 w-5 text-green-500" />;
      case 'failed': return <XCircle className="h-5 w-5 text-red-500" />;
      case 'running': return <RotateCw className="h-5 w-5 text-blue-500 animate-spin" />;
      case 'queued': return <Clock className="h-5 w-5 text-orange-500" />;
      case 'cancelled': return <AlertCircle className="h-5 w-5 text-gray-500" />;
      default: return <Activity className="h-5 w-5" />;
    }
  };

  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h2 className="text-3xl font-bold">Job Monitor</h2>
          <p className="text-muted-foreground mt-1">Track generation and upload progress</p>
        </div>
        <div className="flex gap-2">
          {['all', 'running', 'queued', 'completed', 'failed'].map((f) => (
            <button
              key={f}
              onClick={() => { setFilter(f); }}
              className={`px-3 py-2 rounded-lg text-sm capitalize transition-all ${
                filter === f ? 'bg-primary text-primary-foreground' : 'border border-border hover:bg-accent'
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="grid grid-cols-12 gap-4 px-6 py-3 border-b border-border text-sm font-medium text-muted-foreground">
          <div className="col-span-1">Status</div>
          <div className="col-span-2">Type</div>
          <div className="col-span-1">Progress</div>
          <div className="col-span-2">Project ID</div>
          <div className="col-span-3">Created</div>
          <div className="col-span-2">Completed</div>
          <div className="col-span-1">Actions</div>
        </div>
        
        <div className="divide-y divide-border">
          {jobs.length === 0 && (
            <div className="px-6 py-8 text-center text-muted-foreground">
              No jobs found.
            </div>
          )}
          {jobs.map((job) => (
            <div key={job.id} className="grid grid-cols-12 gap-4 px-6 py-4 items-center hover:bg-accent/50">
              <div className="col-span-1">{getStatusIcon(job.status)}</div>
              <div className="col-span-2">
                <span className="capitalize font-medium">{job.job_type}</span>
              </div>
              <div className="col-span-1">
                <div className="w-full bg-muted rounded-full h-2">
                  <div 
                    className={`h-2 rounded-full ${
                      job.status === 'completed' ? 'bg-green-500' : 
                      job.status === 'failed' ? 'bg-red-500' : 'bg-primary'
                    }`}
                    style={{ width: `${job.progress || 0}%` }}
                  />
                </div>
                <span className="text-xs text-muted-foreground">{job.progress || 0}%</span>
              </div>
              <div className="col-span-2 text-sm">{job.project_id || '-'}</div>
              <div className="col-span-3 text-sm text-muted-foreground">
                {job.created_at ? new Date(job.created_at).toLocaleString() : '-'}
              </div>
              <div className="col-span-2 text-sm text-muted-foreground">
                {job.completed_at ? new Date(job.completed_at).toLocaleString() : '-'}
              </div>
              <div className="col-span-1">
                {(job.status === 'queued' || job.status === 'running') && (
                  <button
                    onClick={() => cancelJob(job.id)}
                    className="text-sm text-red-500 hover:text-red-700"
                  >
                    Cancel
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default JobMonitor;
