import pytest
from pydantic import ValidationError
from src.core.schemas import AnalysisJobResponse, AnalysisJobStatus

def test_analysis_job_response_progress_validation():
    # Valid values
    AnalysisJobResponse(job_id="test", status=AnalysisJobStatus.PENDING, progress=0.0)
    AnalysisJobResponse(job_id="test", status=AnalysisJobStatus.PROCESSING, progress=0.5)
    AnalysisJobResponse(job_id="test", status=AnalysisJobStatus.COMPLETED, progress=1.0)
    
    # Invalid values
    with pytest.raises(ValidationError):
        AnalysisJobResponse(job_id="test", status=AnalysisJobStatus.PENDING, progress=1.1)
        
    with pytest.raises(ValidationError):
        AnalysisJobResponse(job_id="test", status=AnalysisJobStatus.PENDING, progress=-0.1)
        
    with pytest.raises(ValidationError):
        AnalysisJobResponse(job_id="test", status=AnalysisJobStatus.PENDING, progress=100.0)
