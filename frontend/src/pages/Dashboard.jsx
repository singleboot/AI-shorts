import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Plus, Play, Pause, Calendar, Film, TrendingUp } from 'lucide-react';
import api from '../api/client';

function Dashboard() {
  const [projects, setProjects] = useState([]);
  const [uploads, setUploads] = useState([]);
  const [stats, setStats] = useState({ total: 0, active: 0, pending: 0 });

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 30000);
    return () => clearInterval(interval);
  }, []);

  const loadData = async () => {
    try {
      const [projRes, uploadRes] = await Promise.all([
        api.get('/projects/'),
        api.get('/uploads/')
      ]);
      setProjects(projRes.data || []);
      setUploads(uploadRes.data || []);
      setStats({
        total: projRes.data?.length || 0,
        active: projRes.data?.filter(p => p.status === 'active').length || 0,
        pending: uploadRes.data?.filter(u => u.status === 'queued').length || 0
      });
    } catch (e) {
      console.error('Failed to load dashboard', e);
    }
  };

  const toggleProject = async (id, currentStatus) => {
    const newStatus = currentStatus === 'active' ? 'paused' : 'active';
    try {
      await api.put(`/projects/${id}`, { status: newStatus });
      loadData();
    } catch (e) {
      console.error(e);
    }
  };

  const triggerBatch = async (id) => {
    try {
      await api.post(`/projects/${id}/batch`);
      alert('Batch generation started! Check Jobs page.');
    } catch (e) {
      alert('Failed to start batch: ' + e.message);
    }
  };

  return (
    <div className="p-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h2 className="text-3xl font-bold">Dashboard</h2>
          <p className="text-muted-foreground mt-1">Manage your YouTube Shorts projects</p>
        </div>
        <Link
          to="/wizard"
          className="inline-flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-lg hover:bg-primary/90"
        >
          <Plus className="h-4 w-4" />
          New Project
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-primary/10 rounded-lg">
              <Film className="h-6 w-6 text-primary" />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Total Projects</p>
              <p className="text-2xl font-bold">{stats.total}</p>
            </div>
          </div>
        </div>
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-green-500/10 rounded-lg">
              <TrendingUp className="h-6 w-6 text-green-500" />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Active</p>
              <p className="text-2xl font-bold">{stats.active}</p>
            </div>
          </div>
        </div>
        <div className="bg-card border border-border rounded-xl p-6">
          <div className="flex items-center gap-4">
            <div className="p-3 bg-orange-500/10 rounded-lg">
              <Calendar className="h-6 w-6 text-orange-500" />
            </div>
            <div>
              <p className="text-sm text-muted-foreground">Pending Uploads</p>
              <p className="text-2xl font-bold">{stats.pending}</p>
            </div>
          </div>
        </div>
      </div>

      {/* Projects */}
      <div className="bg-card border border-border rounded-xl overflow-hidden">
        <div className="px-6 py-4 border-b border-border">
          <h3 className="text-lg font-semibold">Projects</h3>
        </div>
        <div className="divide-y divide-border">
          {projects.length === 0 && (
            <div className="p-8 text-center text-muted-foreground">
              <Film className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p>No projects yet. Create your first automated Shorts project!</p>
              <Link to="/wizard" className="text-primary hover:underline mt-2 inline-block">
                Create Project
              </Link>
            </div>
          )}
          {projects.map((project) => (
            <div key={project.id} className="px-6 py-4 flex items-center justify-between hover:bg-accent/50">
              <div className="flex-1">
                <div className="flex items-center gap-3">
                  <h4 className="font-semibold">{project.name}</h4>
                  <span className={`text-xs px-2 py-1 rounded-full ${
                    project.status === 'active' ? 'bg-green-500/10 text-green-600' : 'bg-gray-500/10 text-gray-600'
                  }`}>
                    {project.status}
                  </span>
                </div>
                <p className="text-sm text-muted-foreground mt-1">
                  {project.category} {project.subcategory && `• ${project.subcategory}`} • {project.visual_type}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => toggleProject(project.id, project.status)}
                  className="p-2 hover:bg-accent rounded-lg"
                  title={project.status === 'active' ? 'Pause' : 'Activate'}
                >
                  {project.status === 'active' ? <Pause className="h-4 w-4" /> : <Play className="h-4 w-4" />}
                </button>
                <button
                  onClick={() => triggerBatch(project.id)}
                  className="px-3 py-2 bg-primary text-primary-foreground rounded-lg text-sm hover:bg-primary/90"
                >
                  Generate Now
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Recent Uploads */}
      {uploads.length > 0 && (
        <div className="mt-8 bg-card border border-border rounded-xl overflow-hidden">
          <div className="px-6 py-4 border-b border-border">
            <h3 className="text-lg font-semibold">Recent Uploads</h3>
          </div>
          <div className="divide-y divide-border">
            {uploads.slice(0, 5).map((upload) => (
              <div key={upload.id} className="px-6 py-4 flex items-center justify-between">
                <div>
                  <p className="font-medium">{upload.title || 'Untitled'}</p>
                  <p className="text-sm text-muted-foreground">
                    {upload.scheduled_for && new Date(upload.scheduled_for).toLocaleString()} • {upload.status}
                  </p>
                </div>
                {upload.youtube_video_id && (
                  <a 
                    href={`https://youtube.com/shorts/${upload.youtube_video_id}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-primary hover:underline text-sm"
                  >
                    View on YouTube
                  </a>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default Dashboard;
