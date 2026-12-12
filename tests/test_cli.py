import subprocess
import unittest

from uri_rr_check import cli


def ok(priority=10, weight=1, target='h:'):
    return 'priority: {}\nweight: {}\ntarget: {}\n'.format(priority, weight, target)


CASES = {
    'too_large': (b'A' * 2049, 'too-large'),
    'too_large_nul': (b'A' * 2048 + b'\0', 'too-large'),
    'full_file': (b'A' * 2048, 'bad-shape'),
    'padded_clean': (b'URI 10 1 "https://files.internal/public"' .ljust(2048, b' '), ok(target='https://files.internal/public')),
    'nul': (b'\0', 'bad-encoding'), 'bad_utf8': (b'\xff', 'bad-encoding'),
    'trailing_lf': ('10 1 "h:"\n', ok()), 'trailing_crlf': ('10 1 "h:"\r\n', ok()),
    'trailing_cr': ('10 1 "h:"\r', ok()), 'extra_line': ('10 1 "h:"\n\n', 'extra-line'),
    'tabs': ('10\t1\t"h:"', ok()), 'spaces': ('10  1   "h:a b"', ok(target='h:a b')),
    'form_feed_priority': ('1\f0 1 "h:"', 'bad-priority'),
    'vertical_tab_glues': ('10 1\v"h:"', 'bad-shape'),
    'form_feed_after_colon': ('10 1 "h:\f"', ok(target='h:\f')),
    'line_separator_after_colon': ('10 1 "h:\u2028"', ok(target='h:\u2028')),
    'line_separator_priority': ('1\u20280 1 "h:"', 'bad-priority'),
    'semicolon_after': ('10 1 "h:";', 'bad-shape'), 'semicolon_before': ('10 1 ; "h:"', 'bad-target'),
    'semicolon_inside': ('10 1 "h:a;b"', ok(target='h:a;b')), 'paren_scheme': ('10 1 "(h:)"', 'bad-scheme'),
    'lower_prefix': ('uri 00010 00001 "H:"', ok(target='H:')),
    'mixed_case': ('Uri 1 2 "Ab:"', ok(1, 2, 'Ab:')), 'leading_zeros': ('00000 00000 "h:"', ok(0, 0)),
    'second_uri': ('URI URI 10 1 "h:"', 'bad-priority'), 'uri2': ('URI2 10 1 "h:"', 'bad-priority'),
    'kelvin': ('\u212aRI 10 1 "h:"', 'bad-priority'), 'empty': ('', 'bad-shape'),
    'whitespace_only': (' \t', 'bad-shape'), 'only_uri': ('URI', 'bad-shape'),
    'missing_weight': ('10', 'bad-shape'), 'missing_target': ('10 1', 'bad-shape'),
    'owner': ('host 3600 IN URI 10 1 "h:"', 'bad-priority'), 'generic_rdata': ('\\# 4 abcd', 'bad-priority'),
    'unclosed': ('10 1 "h:', 'bad-shape'), 'unclosed_wins': ('+1 1 "h:', 'bad-shape'),
    'after_quote': ('10 1 "h:" extra', 'bad-shape'), 'trail_space': ('10 1 "h:" \t', ok()),
    'nbsp_after': ('10 1 "h:"\u00a0', 'bad-shape'),
    'weight_before_empty': ('10 zz ""', 'bad-weight'), 'shape_before_empty': ('10 1 "" x', 'bad-shape'),
    'zero': ('0 0 "h:"', ok(0, 0)), 'max': ('65535 65535 "ab:"', ok(65535, 65535, 'ab:')),
    'unquoted': ('10 1 https://files.internal/public', 'bad-target'), 'single_quote': ("10 1 'h:'", 'bad-target'),
    'unquoted_bad_priority': ('99999 1 https://files.internal/x', 'bad-priority'),
    'empty_target': ('10 1 ""', 'empty-target'), 'spaces_inside': ('10 1 "   "', 'bad-scheme'),
    'space_scheme': ('10 1 " h:"', 'bad-scheme'), 'h_colon': ('10 1 "h:"', ok()),
    'symbols': ('10 1 "h+.-:"', ok(target='h+.-:')), 'upper': ('10 1 "HTTP://files.internal/X"', ok(target='HTTP://files.internal/X')),
    'unknown_scheme': ('10 1 "qqq:"', ok(target='qqq:')), 'colon_only': ('10 1 ":"', 'bad-scheme'),
    'digit_scheme': ('10 1 "1h:"', 'bad-scheme'), 'under_scheme': ('10 1 "h_t:"', 'bad-scheme'),
    'nonascii_scheme': ('10 1 "hé:"', 'bad-scheme'), 'noscheme': ('10 1 "noscheme"', 'bad-scheme'),
    'cafe': ('10 1 "h:café"', ok(target='h:café')), 'over_255': ('10 1 "h:' + 'a' * 300 + '"', ok(target='h:' + 'a' * 300)),
    'backslash_data': ('10 1 "h:\\"', ok(target='h:\\')), 'second_quote': ('10 1 "h:""', 'bad-shape'),
    'glued_quote': ('10 1"h:"', 'bad-shape'), 'marker_bad_target': ('10 1 userinfo-marker', 'bad-target'),
    'marker_bad_priority': ('x 1 "h:userinfo-marker"', 'bad-priority'),
    'marker_bad_scheme': ('10 1 "userinfo-marker"', 'bad-scheme'),
    'bom': ('\ufeff10 1 "h:"', 'bad-priority'), 'first_error': ('0 nope "bad"', 'bad-weight'),
}
for name, value in [('six', '065535'), ('too_big', '65536'), ('five_over', '99999'), ('plus', '+1'), ('minus', '-1'), ('decimal', '1.0'), ('word', 'no'), ('unicode_digit', '١')]:
    CASES['priority_' + name] = (value + ' 1 "h:"', 'bad-priority')
for name, value in [('six', '000001'), ('minus', '-1'), ('plus', '+1'), ('decimal', '1.0'), ('underscore', '1_0'), ('word', 'zz')]:
    CASES['weight_' + name] = ('10 ' + value + ' "h:"', 'bad-weight')


class ParseTests(unittest.TestCase):
    pass


def make_case(data, expected):
    def test(self):
        if isinstance(data, str):
            data_bytes = data.encode('utf-8')
        else:
            data_bytes = data
        wanted = expected if '\n' in expected else 'error ' + expected + '\n'
        self.assertEqual(cli.parse(data_bytes), wanted)
    return test


for name, case in CASES.items():
    setattr(ParseTests, 'test_' + name, make_case(*case))


class CommandTests(unittest.TestCase):
    def run_module(self, module, *args, env=None):
        return subprocess.run(['python3', '-B', '-m', module, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)

    def test_module_entry_points(self):
        for path, expected, status in [('samples/clean.txt', ok(target='https://files.internal/public'), 0), ('samples/failing.txt', 'error empty-target\n', 1)]:
            for module in ('uri_rr_check', 'uri_rr_check.cli'):
                result = self.run_module(module, path)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (status, expected.encode(), b''))

    def test_clean_sample(self):
        self.test_module_entry_points()

    def test_failing_sample(self):
        self.test_module_entry_points()

    def test_help_columns(self):
        for columns in ('40', '80'):
            for flag in ('-h', '--help'):
                result = self.run_module('uri_rr_check', flag, env={'COLUMNS': columns})
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'usage: uri-rr-check <file>\n', b''))

    def test_missing_path(self):
        result = self.run_module('uri_rr_check', 'missing-file')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'uri-rr-check: unreadable\n'))

    def test_directory(self):
        result = self.run_module('uri_rr_check', '.')
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'uri-rr-check: unreadable\n'))

    def test_usage_nul(self):
        # NUL cannot be passed through an operating system argument vector.
        self.assertEqual(invoke(['\0']), (2, '', 'uri-rr-check: usage error\n'))


def usage_case(args):
    def test(self):
        result = self.run_module('uri_rr_check', *args)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b'uri-rr-check: usage error\n'))
    return test


for name, args in [('missing', []), ('extra', ['a', 'b']), ('unknown', ['--unknown']), ('empty', ['']), ('dash', ['-']), ('newline', ['a\nb']), ('cr', ['a\rb'])]:
    setattr(CommandTests, 'test_usage_' + name, usage_case(args))


def invoke(args, opener=None):
    class Sink:
        def __init__(self): self.value = ''
        def write(self, value): self.value += value
    stdout, stderr = Sink(), Sink()
    old_out, old_err = cli.sys.stdout, cli.sys.stderr
    try:
        cli.sys.stdout, cli.sys.stderr = stdout, stderr
        status = cli.main(args) if opener is None else cli.main(args, opener)
    finally:
        cli.sys.stdout, cli.sys.stderr = old_out, old_err
    return status, stdout.value, stderr.value


class OpenerTests(unittest.TestCase):
    def test_synthetic_samples(self):
        for data, expected, status in [(b'URI 10 1 "https://files.internal/public"\n', ok(target='https://files.internal/public'), 0), (b'10 1 ""\n', 'error empty-target\n', 1)]:
            class Reader:
                def __enter__(self): return self
                def __exit__(self, *args): pass
                def read(self, limit):
                    self.limit = limit
                    return data
            reader = Reader()
            self.assertEqual(invoke(['file'], lambda path, mode: reader), (status, expected, ''))
            self.assertEqual(reader.limit, 2049)


    def test_read_error(self):
        class Reader:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, limit):
                self.limit = limit
                raise IsADirectoryError()
        reader = Reader()
        self.assertEqual(invoke(['file'], lambda path, mode: reader), (2, '', 'uri-rr-check: unreadable\n'))
        self.assertEqual(reader.limit, 2049)

    def test_empty_target_zero(self):
        self.assertEqual(cli.parse(b'0 0 ""'), 'error empty-target\n')
