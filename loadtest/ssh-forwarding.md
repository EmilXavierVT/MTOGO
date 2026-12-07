# Mac SSH forwarding capacity

The system OpenSSH 10.3p1 client on the measured Mac exits with
`poll: Invalid argument` around 1,000 open TCP forwarding channels. This also
aborted the first December 7 remote full-profile attempt at 665 observed VUs.
Virtual users and TCP connections are different counts: keep-alive connections
and requests that are still finishing can coexist.

The [OpenSSH portable fallback](https://github.com/openssh/openssh-portable/blob/V_10_3_P1/openbsd-compat/bsd-poll.c)
implements `ppoll` using descriptor sets and rejects descriptors at `FD_SETSIZE`.
[Apple's select documentation](https://developer.apple.com/library/archive/documentation/System/Conceptual/ManPages_iPhoneOS/man2/select.2.html)
describes the default 1,024 limit and the compilation settings for larger sets.
Raising the shell's file limit does not enlarge these compiled structures.
An idle-channel timeout did not prevent the immediate local reproduction.

There is a second, independent limit: the droplet's dedicated sshd process had
1,021 descriptors open against a soft limit of 1,024. It rejected new forwarding
channels while the Mac client's process remained alive. That attempt reached
1,000 VUs but was stopped and retained as transport-limited evidence.

The runner now executes a small setup command on the **same forwarding connection**.
It verifies that its immediate parent is sshd, raises only that parent's soft
descriptor limit to at least 16,384 without changing its hard limit, and confirms
readiness before allowing traffic. The private `tunnel-session.json` records the
PID and before/after limits. Setup fails before traffic if capacity is unavailable.
The setup ends with stdin EOF/disconnect or after one hour; closing the tunnel
ends this disposable SSH session. No daemon configuration or other session's
limit is changed.

Use the manual regression against a disposable, loopback-only SSH server on this
Mac. Its SSH fixture deliberately starts sshd with a 1,024 soft limit. It requires
Docker and downloads the fixture's SSH server package. It does
not connect to the shared droplet or an application database. It acknowledges
each connection through the SSH forwarding path and holds 2,048 connections open
together; any missing acknowledgment or dead tunnel fails the command.
Ephemeral fixture keys and its labeled container are removed afterward. Results
and the client hash remain under `.loadtest/ssh-probe-*`.

```sh
python3 loadtest/ssh-forwarding-probe.py --client /usr/bin/ssh
```

The command above reproduces the failure on this Mac. A separate upstream client
can be built with larger descriptor sets; this changes neither system SSH nor the
server. Xcode command-line tools and an existing Homebrew OpenSSL 3 installation
are needed. The archive hash below matches the base64 SHA256 in the
[upstream 10.3 release announcement](https://www.openssh.org/txt/release-10.3).
Only the SSH client is built; no daemon is installed or started on the Mac.

```sh
umask 077
mkdir -p .loadtest/ssh-client
curl --fail --location https://cdn.openbsd.org/pub/OpenBSD/OpenSSH/portable/openssh-10.3p1.tar.gz \
  --output .loadtest/ssh-client/openssh-10.3p1.tar.gz
printf '%s  %s\n' 56682a36bb92dcf4b4f016fd8ec8e74059b79a8de25c15d670d731e7d18e45f4 \
  .loadtest/ssh-client/openssh-10.3p1.tar.gz | shasum -a 256 -c -
tar -xzf .loadtest/ssh-client/openssh-10.3p1.tar.gz -C .loadtest/ssh-client
(
  cd .loadtest/ssh-client/openssh-10.3p1
  ./configure --prefix="$PWD/private-install" --with-ssl-dir="$(brew --prefix openssl@3)" \
    --without-security-key-builtin CPPFLAGS='-DFD_SETSIZE=16384 -D_DARWIN_UNLIMITED_SELECT'
  make -j 8 ssh
)
python3 loadtest/ssh-forwarding-probe.py --client "$PWD/.loadtest/ssh-client/openssh-10.3p1/ssh" --prepare-session
python3 scripts/loadtest.py prepare --environment droplet --image-state <fresh-local-state> \
  --ssh-client "$PWD/.loadtest/ssh-client/openssh-10.3p1/ssh"
```

The chosen executable is stored in that run's private state and used by later
run/report/clean commands. Strict host keys, separate monitored forwarding and
private command connection reuse remain enabled. The measured environment records
the client path, version and binary SHA256. A successful forwarding regression
establishes transport capacity; the real guarded 1,000-VU profile is still required.
Omitting `--prepare-session` with the capable client reproduces the separate
server-session failure around 1,015 acknowledged connections. Using both the
capable client and the runner's setup passes all 2,048 acknowledged connections.
