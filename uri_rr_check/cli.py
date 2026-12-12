import sys


def parse(data):
    if len(data) > 2048:
        return 'error too-large\n'
    if b'\0' in data:
        return 'error bad-encoding\n'
    try:
        line = data.decode('utf-8')
    except UnicodeDecodeError:
        return 'error bad-encoding\n'
    if line.endswith('\r\n'):
        line = line[:-2]
    elif line.endswith(('\r', '\n')):
        line = line[:-1]
    if '\r' in line or '\n' in line:
        return 'error extra-line\n'

    # Only ASCII space and tab separate the first fields.
    line = line.lstrip(' \t')

    def take_token(text):
        end = 0
        while end < len(text) and text[end] not in ' \t':
            end += 1
        return text[:end], text[end:].lstrip(' \t')

    first, rest = take_token(line)
    if len(first) == 3 and all(
        'a' <= c <= 'z' or 'A' <= c <= 'Z' for c in first
    ) and first.lower() == 'uri':
        first, rest = take_token(rest)
    second, target_field = take_token(rest)
    if not first or not second or not target_field:
        return 'error bad-shape\n'
    fields = (first, second)
    if target_field.startswith('"'):
        close = target_field.find('"', 1)
        if close < 0 or target_field[close + 1:].strip(' \t'):
            return 'error bad-shape\n'
    for index, name in ((0, 'priority'), (1, 'weight')):
        token = fields[index]
        if not 1 <= len(token) <= 5 or any(c < '0' or c > '9' for c in token):
            return 'error bad-' + name + '\n'
        if int(token) > 65535:
            return 'error bad-' + name + '\n'
    if not target_field.startswith('"'):
        return 'error bad-target\n'
    target = target_field[1:close]
    if not target:
        return 'error empty-target\n'
    colon = target.find(':')
    scheme = target[:colon] if colon >= 0 else ''
    if not scheme or not ('a' <= scheme[0] <= 'z' or 'A' <= scheme[0] <= 'Z'):
        return 'error bad-scheme\n'
    if any(not ('a' <= c <= 'z' or 'A' <= c <= 'Z' or '0' <= c <= '9' or c in '+.-') for c in scheme[1:]):
        return 'error bad-scheme\n'
    return 'priority: {}\nweight: {}\ntarget: {}\n'.format(int(fields[0]), int(fields[1]), target)


def main(argv=None, opener=open):
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ('-h', '--help'):
        sys.stdout.write('usage: uri-rr-check <file>\n')
        return 0
    if len(argv) != 1 or not argv[0] or argv[0].startswith('-') or any(c in argv[0] for c in '\r\n\0'):
        sys.stderr.write('uri-rr-check: usage error\n')
        return 2
    try:
        with opener(argv[0], 'rb') as source:
            data = source.read(2049)
    except OSError:
        sys.stderr.write('uri-rr-check: unreadable\n')
        return 2
    result = parse(data)
    sys.stdout.write(result)
    return 1 if result.startswith('error ') else 0


if __name__ == '__main__':
    sys.exit(main())
