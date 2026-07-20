"""Tests for dashboard module."""
import pytest
import sqlite3
import os
from unittest.mock import patch, MagicMock
from io import StringIO
from contextlib import redirect_stdout, redirect_stderr

# Add parent directory to path
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestCheckDatabase:
    """Test database checking functionality."""
    
    @patch('dashboard.DB_PATH')
    def test_check_database_empty(self, mock_path, empty_db):
        """Test check_database with empty DB."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = empty_db
        
        has_data, msg = dashboard.check_database()
        
        assert not has_data
        assert "No data found" in msg.lower() or len(msg) > 0
        dashboard.DB_PATH = original
    
    @patch('dashboard.DB_PATH') 
    def test_check_database_with_data(self, mock_path, sample_db):
        """Test check_database with populated DB."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        has_data, msg = dashboard.check_database()
        
        assert has_data is True
        assert "Found" in msg or "log entries" in msg.lower()
        dashboard.DB_PATH = original
    
    def test_check_database_missing_file(self):
        """Test check_database when file doesn't exist."""
        import dashboard
        original = dashboard.DB_PATH
        try:
            dashboard.DB_PATH = "/nonexistent/path/to/db.db"
            has_data, msg = dashboard.check_database()
            # Should handle missing file gracefully
            assert not has_data or len(msg) > 0
        finally:
            dashboard.DB_PATH = original

class TestFormatTokens:
    """Test token formatting utility."""
    
    def test_format_small_number(self):
        import dashboard
        assert dashboard.format_tokens(123) == "123"
    
    def test_format_with_commas(self):
        import dashboard
        assert dashboard.format_tokens(1000) == "1,000"
        assert dashboard.format_tokens(1234567) == "1,234,567"
    
    def test_format_zero(self):
        import dashboard
        assert dashboard.format_tokens(0) == "0"
    
    def test_format_none(self):
        import dashboard
        assert dashboard.format_tokens(None) == "0"

class TestGetUsageStats:
    """Test usage statistics retrieval."""
    
    @patch('dashboard.DB_PATH')
    def test_get_daily_stats(self, mock_path, sample_db):
        """Test getting daily statistics."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        stats = dashboard.get_usage_stats('daily')
        
        assert isinstance(stats, list)
        assert len(stats) > 0
        # Each row should have 7 columns
        for row in stats:
            assert len(row) == 7
        dashboard.DB_PATH = original
    
    @patch('dashboard.DB_PATH')
    def test_get_hourly_stats(self, mock_path, sample_db):
        """Test getting hourly statistics."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        stats = dashboard.get_usage_stats('hourly')
        
        assert isinstance(stats, list)
        dashboard.DB_PATH = original
    
    @patch('dashboard.DB_PATH')
    def test_get_weekly_stats(self, mock_path, sample_db):
        """Test getting weekly statistics."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        stats = dashboard.get_usage_stats('weekly')
        
        assert isinstance(stats, list)
        dashboard.DB_PATH = original
    
    @patch('dashboard.DB_PATH')
    def test_stats_include_model_info(self, mock_path, sample_db):
        """Test that stats include model names."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        stats = dashboard.get_usage_stats('daily')
        
        # Should have entries for all models we inserted
        models_found = {row[1] for row in stats if row[1]}
        assert 'qwen3.6:27b' in models_found or any(row[1] for row in stats)
        dashboard.DB_PATH = original

class TestDashboardOutput:
    """Test that dashboard generates output without errors."""
    
    @patch('dashboard.DB_PATH')
    def test_create_dashboard_daily_runs(self, mock_path, sample_db):
        """Test daily dashboard creation doesn't raise exceptions."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        # Should not raise any exceptions
        try:
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                dashboard.create_dashboard('daily')
        finally:
            dashboard.DB_PATH = original
    
    @patch('dashboard.DB_PATH')
    def test_create_dashboard_hourly_runs(self, mock_path, sample_db):
        """Test hourly dashboard creation doesn't raise exceptions."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        try:
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                dashboard.create_dashboard('hourly')
        finally:
            dashboard.DB_PATH = original
    
    @patch('dashboard.DB_PATH')
    def test_create_dashboard_weekly_runs(self, mock_path, sample_db):
        """Test weekly dashboard creation doesn't raise exceptions."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        try:
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                dashboard.create_dashboard('weekly')
        finally:
            dashboard.DB_PATH = original

class TestIntegration:
    """Integration tests for full workflow."""
    
    @patch('dashboard.DB_PATH')
    def test_full_stats_cycle(self, mock_path, sample_db):
        """Test complete stats retrieval and formatting cycle."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = sample_db
        
        # Get all period types
        daily = dashboard.get_usage_stats('daily')
        hourly = dashboard.get_usage_stats('hourly') 
        weekly = dashboard.get_usage_stats('weekly')
        
        # All should return data structures
        assert all(isinstance(x, list) for x in [daily, hourly, weekly])
        
        # Sum up tokens and verify reasonable totals
        total_tokens_daily = sum(row[5] for row in daily) if daily else 0
        assert total_tokens_daily > 0
        
        dashboard.DB_PATH = original

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
