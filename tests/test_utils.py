"""Unit tests for utility functions."""

import pytest
from pathlib import Path
import shutil

from app.utils import cleanup_file, cleanup_directory, format_duration, get_file_size_mb


class TestCleanupFile:
    """Tests for cleanup_file function."""

    def test_cleanup_existing_file(self, temp_dir):
        """Test cleaning up an existing file."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("test content")

        assert test_file.exists()
        result = cleanup_file(test_file)

        assert result is True
        assert not test_file.exists()

    def test_cleanup_non_existing_file(self, temp_dir):
        """Test cleaning up a non-existent file."""
        test_file = temp_dir / "non_existent.txt"

        result = cleanup_file(test_file)
        assert result is False

    def test_cleanup_file_with_error_ignored(self, temp_dir):
        """Test cleanup file with permission error (ignored)."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")

        # Mock unlink to raise exception
        original_unlink = test_file.unlink

        def mock_unlink():
            raise PermissionError("No permission")

        test_file.unlink = mock_unlink

        result = cleanup_file(test_file, ignore_errors=True)
        assert result is False

        # Restore original method and clean up
        test_file.unlink = original_unlink
        test_file.unlink()

    def test_cleanup_file_with_error_raised(self, temp_dir):
        """Test cleanup file with error raised."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("test")

        # Mock unlink to raise exception
        original_unlink = test_file.unlink

        def mock_unlink():
            raise PermissionError("No permission")

        test_file.unlink = mock_unlink

        with pytest.raises(PermissionError):
            cleanup_file(test_file, ignore_errors=False)

        # Restore and clean up
        test_file.unlink = original_unlink
        test_file.unlink()


class TestCleanupDirectory:
    """Tests for cleanup_directory function."""

    def test_cleanup_existing_directory(self, temp_dir):
        """Test cleaning up an existing directory."""
        test_subdir = temp_dir / "subdir"
        test_subdir.mkdir()
        (test_subdir / "file1.txt").write_text("content1")
        (test_subdir / "file2.txt").write_text("content2")

        assert test_subdir.exists()
        result = cleanup_directory(test_subdir)

        assert result is True
        assert not test_subdir.exists()

    def test_cleanup_non_existing_directory(self, temp_dir):
        """Test cleaning up a non-existent directory."""
        test_subdir = temp_dir / "non_existent"

        result = cleanup_directory(test_subdir)
        assert result is False

    def test_cleanup_directory_with_nested_structure(self, temp_dir):
        """Test cleaning up directory with nested structure."""
        test_subdir = temp_dir / "parent"
        test_subdir.mkdir()
        (test_subdir / "child1").mkdir()
        (test_subdir / "child2").mkdir()
        (test_subdir / "child1" / "file.txt").write_text("content")

        result = cleanup_directory(test_subdir)

        assert result is True
        assert not test_subdir.exists()

    def test_cleanup_file_not_directory(self, temp_dir):
        """Test cleanup_directory on a file (not directory)."""
        test_file = temp_dir / "file.txt"
        test_file.write_text("content")

        result = cleanup_directory(test_file)
        assert result is False
        assert test_file.exists()  # File should still exist

        # Clean up
        test_file.unlink()

    def test_cleanup_directory_with_error_ignored(self, temp_dir):
        """Test cleanup directory with error ignored."""
        test_subdir = temp_dir / "subdir"
        test_subdir.mkdir()

        # Mock rmtree to raise exception
        original_rmtree = shutil.rmtree

        def mock_rmtree(path):
            raise PermissionError("No permission")

        shutil.rmtree = mock_rmtree

        result = cleanup_directory(test_subdir, ignore_errors=True)
        assert result is False

        # Restore and clean up
        shutil.rmtree = original_rmtree
        shutil.rmtree(test_subdir)

    def test_cleanup_directory_with_error_raised(self, temp_dir):
        """Test cleanup directory with error raised."""
        test_subdir = temp_dir / "subdir"
        test_subdir.mkdir()

        # Mock rmtree to raise exception
        original_rmtree = shutil.rmtree

        def mock_rmtree(path):
            raise PermissionError("No permission")

        shutil.rmtree = mock_rmtree

        with pytest.raises(PermissionError):
            cleanup_directory(test_subdir, ignore_errors=False)

        # Restore and clean up
        shutil.rmtree = original_rmtree
        shutil.rmtree(test_subdir)


class TestFormatDuration:
    """Tests for format_duration function."""

    def test_format_duration_none(self):
        """Test formatting None duration."""
        result = format_duration(None)
        assert result == "Unknown"

    def test_format_duration_seconds_only(self):
        """Test formatting duration with seconds only."""
        result = format_duration(45)
        assert result == "00:45"

    def test_format_duration_minutes_and_seconds(self):
        """Test formatting duration with minutes and seconds."""
        result = format_duration(125)
        assert result == "02:05"

    def test_format_duration_hours_minutes_seconds(self):
        """Test formatting duration with hours, minutes, and seconds."""
        result = format_duration(3665)
        assert result == "01:01:05"

    def test_format_duration_zero(self):
        """Test formatting zero duration."""
        result = format_duration(0)
        assert result == "00:00"

    def test_format_duration_exactly_one_hour(self):
        """Test formatting exactly one hour."""
        result = format_duration(3600)
        assert result == "01:00:00"

    def test_format_duration_exactly_one_minute(self):
        """Test formatting exactly one minute."""
        result = format_duration(60)
        assert result == "01:00"

    def test_format_duration_large_value(self):
        """Test formatting large duration value."""
        result = format_duration(86400)  # 24 hours
        assert result == "24:00:00"


class TestGetFileSizeMb:
    """Tests for get_file_size_mb function."""

    def test_get_file_size_existing_file(self, temp_dir):
        """Test getting size of existing file."""
        test_file = temp_dir / "test.txt"
        # Create file with known size (1 MB)
        test_file.write_bytes(b"x" * (1024 * 1024))

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(1.0, rel=0.01)

    def test_get_file_size_non_existing_file(self, temp_dir):
        """Test getting size of non-existent file."""
        test_file = temp_dir / "non_existent.txt"

        size = get_file_size_mb(test_file)
        assert size == 0.0

    def test_get_file_size_empty_file(self, temp_dir):
        """Test getting size of empty file."""
        test_file = temp_dir / "empty.txt"
        test_file.write_bytes(b"")

        size = get_file_size_mb(test_file)
        assert size == 0.0

    def test_get_file_size_small_file(self, temp_dir):
        """Test getting size of small file."""
        test_file = temp_dir / "small.txt"
        test_file.write_bytes(b"x" * 1024)  # 1 KB

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(0.0009765625, rel=0.01)  # 1/1024 MB

    def test_get_file_size_large_file(self, temp_dir):
        """Test getting size of large file."""
        test_file = temp_dir / "large.txt"
        # Create 10 MB file
        test_file.write_bytes(b"x" * (10 * 1024 * 1024))

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(10.0, rel=0.01)

    def test_get_file_size_precision(self, temp_dir):
        """Test precision of file size calculation."""
        test_file = temp_dir / "precise.txt"
        # Create file with exact size: 2.5 MB
        test_file.write_bytes(b"x" * (2 * 1024 * 1024 + 512 * 1024))

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(2.5, rel=0.01)
"""Enhanced unit tests for utility functions with edge cases."""

import pytest
from pathlib import Path
import tempfile
import os

from app.utils import cleanup_file, cleanup_directory, format_duration, get_file_size_mb


class TestFormatDurationEdgeCases:
    """Additional edge case tests for format_duration function."""

    @pytest.mark.parametrize("seconds,expected", [
        (0, "00:00"),
        (1, "00:01"),
        (59, "00:59"),
        (60, "01:00"),
        (61, "01:01"),
        (3599, "59:59"),
        (3600, "01:00:00"),
        (3661, "01:01:01"),
        (7200, "02:00:00"),
        (86399, "23:59:59"),
        (86400, "24:00:00"),
        (90061, "25:01:01"),
        (359999, "99:59:59"),
    ])
    def test_format_duration_parametrized(self, seconds, expected):
        """Test format_duration with various durations."""
        result = format_duration(seconds)
        assert result == expected

    def test_format_duration_very_large_value(self):
        """Test format_duration with very large value."""
        # 100 days
        seconds = 100 * 24 * 60 * 60
        result = format_duration(seconds)
        assert "2400:00:00" in result

    def test_format_duration_boundary_at_one_minute(self):
        """Test format_duration at one minute boundary."""
        # Just under one minute
        assert format_duration(59) == "00:59"
        # Exactly one minute
        assert format_duration(60) == "01:00"
        # Just over one minute
        assert format_duration(61) == "01:01"

    def test_format_duration_boundary_at_one_hour(self):
        """Test format_duration at one hour boundary."""
        # Just under one hour
        assert format_duration(3599) == "59:59"
        # Exactly one hour
        assert format_duration(3600) == "01:00:00"
        # Just over one hour
        assert format_duration(3601) == "01:00:01"

    def test_format_duration_single_digit_hours(self):
        """Test format_duration with single digit hours."""
        assert format_duration(3661) == "01:01:01"
        assert format_duration(7325) == "02:02:05"

    def test_format_duration_double_digit_hours(self):
        """Test format_duration with double digit hours."""
        assert format_duration(36000) == "10:00:00"
        assert format_duration(90061) == "25:01:01"

    def test_format_duration_max_minutes_seconds(self):
        """Test format_duration with max minutes and seconds."""
        # 59 minutes 59 seconds
        assert format_duration(3599) == "59:59"
        # 1 hour 59 minutes 59 seconds
        assert format_duration(7199) == "01:59:59"

    def test_format_duration_negative_returns_weird_result(self):
        """Test format_duration with negative value (undefined behavior)."""
        # This documents current behavior, may want to add validation
        result = format_duration(-60)
        # Negative duration will produce strange output
        assert result is not None


class TestCleanupFileEdgeCases:
    """Additional edge case tests for cleanup_file function."""

    def test_cleanup_file_with_unicode_name(self, temp_dir):
        """Test cleanup file with unicode characters in name."""
        test_file = temp_dir / "test_日本語_文件.txt"
        test_file.write_text("content")

        assert test_file.exists()
        result = cleanup_file(test_file)
        assert result is True
        assert not test_file.exists()

    def test_cleanup_file_with_spaces_in_name(self, temp_dir):
        """Test cleanup file with spaces in name."""
        test_file = temp_dir / "test file with spaces.txt"
        test_file.write_text("content")

        assert test_file.exists()
        result = cleanup_file(test_file)
        assert result is True
        assert not test_file.exists()

    def test_cleanup_file_with_special_chars_in_name(self, temp_dir):
        """Test cleanup file with special characters in name."""
        test_file = temp_dir / "test-file_v2.0[final].txt"
        test_file.write_text("content")

        assert test_file.exists()
        result = cleanup_file(test_file)
        assert result is True
        assert not test_file.exists()

    def test_cleanup_file_readonly_file(self, temp_dir):
        """Test cleanup of readonly file."""
        test_file = temp_dir / "readonly.txt"
        test_file.write_text("content")

        # Make file readonly
        test_file.chmod(0o444)

        # Cleanup should still work on most systems
        result = cleanup_file(test_file, ignore_errors=True)
        # Result depends on OS permissions
        # Clean up if it still exists
        if test_file.exists():
            test_file.chmod(0o644)
            test_file.unlink()

    def test_cleanup_file_very_long_filename(self, temp_dir):
        """Test cleanup file with very long filename."""
        # Most filesystems support up to 255 chars
        long_name = "a" * 200 + ".txt"
        test_file = temp_dir / long_name
        test_file.write_text("content")

        result = cleanup_file(test_file)
        assert result is True

    def test_cleanup_file_in_nested_directory(self, temp_dir):
        """Test cleanup file in deeply nested directory."""
        nested_dir = temp_dir / "a" / "b" / "c" / "d"
        nested_dir.mkdir(parents=True, exist_ok=True)
        test_file = nested_dir / "test.txt"
        test_file.write_text("content")

        result = cleanup_file(test_file)
        assert result is True
        assert not test_file.exists()

    def test_cleanup_symlink(self, temp_dir):
        """Test cleanup of symbolic link."""
        test_file = temp_dir / "original.txt"
        test_file.write_text("content")
        symlink = temp_dir / "link.txt"

        try:
            symlink.symlink_to(test_file)
            result = cleanup_file(symlink)
            # Should remove symlink, not target
            assert result is True
            assert not symlink.exists()
            assert test_file.exists()
            test_file.unlink()
        except (OSError, NotImplementedError):
            # Symlinks may not be supported on all systems
            pytest.skip("Symlinks not supported")

    def test_cleanup_file_already_deleted(self, temp_dir):
        """Test cleanup file that was already deleted."""
        test_file = temp_dir / "test.txt"
        test_file.write_text("content")
        test_file.unlink()

        # Try to cleanup already deleted file
        result = cleanup_file(test_file)
        assert result is False


class TestCleanupDirectoryEdgeCases:
    """Additional edge case tests for cleanup_directory function."""

    def test_cleanup_empty_directory(self, temp_dir):
        """Test cleanup of empty directory."""
        empty_dir = temp_dir / "empty"
        empty_dir.mkdir()

        result = cleanup_directory(empty_dir)
        assert result is True
        assert not empty_dir.exists()

    def test_cleanup_directory_with_unicode_names(self, temp_dir):
        """Test cleanup directory with unicode filenames."""
        unicode_dir = temp_dir / "unicode_測試"
        unicode_dir.mkdir()
        (unicode_dir / "file_日本語.txt").write_text("content")
        (unicode_dir / "file_中文.txt").write_text("content")

        result = cleanup_directory(unicode_dir)
        assert result is True
        assert not unicode_dir.exists()

    def test_cleanup_directory_with_many_files(self, temp_dir):
        """Test cleanup directory with many files."""
        many_files_dir = temp_dir / "many_files"
        many_files_dir.mkdir()

        # Create 100 files
        for i in range(100):
            (many_files_dir / f"file_{i}.txt").write_text(f"content {i}")

        result = cleanup_directory(many_files_dir)
        assert result is True
        assert not many_files_dir.exists()

    def test_cleanup_deeply_nested_structure(self, temp_dir):
        """Test cleanup of deeply nested directory structure."""
        base = temp_dir / "level1"
        current = base
        for i in range(10):
            current = current / f"level{i+2}"
        current.mkdir(parents=True, exist_ok=True)
        (current / "deep_file.txt").write_text("content")

        result = cleanup_directory(base)
        assert result is True
        assert not base.exists()

    def test_cleanup_directory_with_hidden_files(self, temp_dir):
        """Test cleanup directory with hidden files."""
        hidden_dir = temp_dir / "hidden"
        hidden_dir.mkdir()
        (hidden_dir / ".hidden_file").write_text("content")
        (hidden_dir / "normal_file.txt").write_text("content")

        result = cleanup_directory(hidden_dir)
        assert result is True
        assert not hidden_dir.exists()

    def test_cleanup_directory_with_large_files(self, temp_dir):
        """Test cleanup directory with large files."""
        large_dir = temp_dir / "large"
        large_dir.mkdir()

        # Create 10MB file
        (large_dir / "large_file.bin").write_bytes(b"x" * (10 * 1024 * 1024))

        result = cleanup_directory(large_dir)
        assert result is True
        assert not large_dir.exists()

    def test_cleanup_directory_mixed_content(self, temp_dir):
        """Test cleanup directory with mixed content types."""
        mixed_dir = temp_dir / "mixed"
        mixed_dir.mkdir()

        # Regular file
        (mixed_dir / "file.txt").write_text("content")
        # Subdirectory with files
        (mixed_dir / "subdir").mkdir()
        (mixed_dir / "subdir" / "nested.txt").write_text("nested")
        # Empty subdirectory
        (mixed_dir / "empty_subdir").mkdir()

        result = cleanup_directory(mixed_dir)
        assert result is True
        assert not mixed_dir.exists()


class TestGetFileSizeMbEdgeCases:
    """Additional edge case tests for get_file_size_mb function."""

    def test_get_file_size_exactly_1kb(self, temp_dir):
        """Test file size of exactly 1 KB."""
        test_file = temp_dir / "1kb.txt"
        test_file.write_bytes(b"x" * 1024)

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(1 / 1024, rel=0.01)

    def test_get_file_size_exactly_1mb(self, temp_dir):
        """Test file size of exactly 1 MB."""
        test_file = temp_dir / "1mb.txt"
        test_file.write_bytes(b"x" * (1024 * 1024))

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(1.0, rel=0.01)

    @pytest.mark.parametrize("kb_size,expected_mb", [
        (1, 0.0009765625),
        (10, 0.009765625),
        (100, 0.09765625),
        (512, 0.5),
        (1024, 1.0),
        (2048, 2.0),
        (5120, 5.0),
    ])
    def test_get_file_size_various_sizes(self, temp_dir, kb_size, expected_mb):
        """Test file sizes with various KB values."""
        test_file = temp_dir / f"test_{kb_size}kb.txt"
        test_file.write_bytes(b"x" * (kb_size * 1024))

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(expected_mb, rel=0.01)

    def test_get_file_size_very_small_file(self, temp_dir):
        """Test file size of very small file (1 byte)."""
        test_file = temp_dir / "tiny.txt"
        test_file.write_bytes(b"x")

        size = get_file_size_mb(test_file)
        assert size > 0
        assert size < 0.001

    def test_get_file_size_unicode_content(self, temp_dir):
        """Test file size with unicode content."""
        test_file = temp_dir / "unicode.txt"
        content = "日本語 " * 1000  # Unicode characters
        test_file.write_text(content, encoding="utf-8")

        size = get_file_size_mb(test_file)
        assert size > 0

    def test_get_file_size_binary_file(self, temp_dir):
        """Test file size of binary file."""
        test_file = temp_dir / "binary.bin"
        # Create binary content
        binary_content = bytes(range(256)) * 1000
        test_file.write_bytes(binary_content)

        size = get_file_size_mb(test_file)
        expected_mb = len(binary_content) / (1024 * 1024)
        assert size == pytest.approx(expected_mb, rel=0.01)

    def test_get_file_size_symlink(self, temp_dir):
        """Test file size of symbolic link."""
        original = temp_dir / "original.txt"
        original.write_bytes(b"x" * (1024 * 1024))
        symlink = temp_dir / "link.txt"

        try:
            symlink.symlink_to(original)
            size = get_file_size_mb(symlink)
            # Should return size of target file
            assert size == pytest.approx(1.0, rel=0.01)
        except (OSError, NotImplementedError):
            pytest.skip("Symlinks not supported")

    def test_get_file_size_multiple_calls(self, temp_dir):
        """Test multiple calls to get_file_size_mb are consistent."""
        test_file = temp_dir / "test.txt"
        test_file.write_bytes(b"x" * (1024 * 1024))

        size1 = get_file_size_mb(test_file)
        size2 = get_file_size_mb(test_file)
        size3 = get_file_size_mb(test_file)

        assert size1 == size2 == size3

    def test_get_file_size_after_modification(self, temp_dir):
        """Test file size after file modification."""
        test_file = temp_dir / "test.txt"
        test_file.write_bytes(b"x" * (1024 * 1024))

        size1 = get_file_size_mb(test_file)
        assert size1 == pytest.approx(1.0, rel=0.01)

        # Modify file
        test_file.write_bytes(b"x" * (2 * 1024 * 1024))

        size2 = get_file_size_mb(test_file)
        assert size2 == pytest.approx(2.0, rel=0.01)

    def test_get_file_size_with_unicode_filename(self, temp_dir):
        """Test get_file_size_mb with unicode filename."""
        test_file = temp_dir / "测试_日本語_파일.txt"
        test_file.write_bytes(b"x" * (1024 * 1024))

        size = get_file_size_mb(test_file)
        assert size == pytest.approx(1.0, rel=0.01)

    def test_get_file_size_directory(self, temp_dir):
        """Test get_file_size_mb on a directory."""
        test_dir = temp_dir / "testdir"
        test_dir.mkdir()

        # Some systems may return a size for directories
        size = get_file_size_mb(test_dir)
        assert size >= 0


class TestUtilsFunctionsIntegration:
    """Integration tests for utility functions."""

    def test_cleanup_and_recreate_cycle(self, temp_dir):
        """Test cleanup and recreation cycle."""
        test_file = temp_dir / "cycle.txt"

        # Create, cleanup, recreate
        for i in range(3):
            test_file.write_text(f"content {i}")
            assert test_file.exists()

            result = cleanup_file(test_file)
            assert result is True
            assert not test_file.exists()

    def test_file_size_and_cleanup_integration(self, temp_dir):
        """Test getting file size then cleaning up."""
        test_file = temp_dir / "test.txt"
        test_file.write_bytes(b"x" * (1024 * 1024))

        # Get size
        size = get_file_size_mb(test_file)
        assert size == pytest.approx(1.0, rel=0.01)

        # Cleanup
        result = cleanup_file(test_file)
        assert result is True

        # Size of non-existent file
        size_after = get_file_size_mb(test_file)
        assert size_after == 0.0

    def test_directory_cleanup_and_size_check(self, temp_dir):
        """Test directory operations."""
        test_dir = temp_dir / "testdir"
        test_dir.mkdir()

        # Add files
        file1 = test_dir / "file1.txt"
        file2 = test_dir / "file2.txt"
        file1.write_bytes(b"x" * (1024 * 1024))
        file2.write_bytes(b"x" * (2 * 1024 * 1024))

        # Check sizes
        size1 = get_file_size_mb(file1)
        size2 = get_file_size_mb(file2)
        assert size1 == pytest.approx(1.0, rel=0.01)
        assert size2 == pytest.approx(2.0, rel=0.01)

        # Cleanup directory
        result = cleanup_directory(test_dir)
        assert result is True
        assert not test_dir.exists()
        assert not file1.exists()
        assert not file2.exists()
