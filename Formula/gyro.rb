class Gyro < Formula
  desc "Open-source local-first coding agent workspace CLI"
  homepage "https://github.com/wytzeh197/Gyro"
  version "0.2.3"
  license "Apache-2.0"

  on_macos do
    on_arm do
      url "https://github.com/wytzeh197/Gyro/releases/download/v0.2.3/gyro-cli-#{version}-aarch64-apple-darwin.tar.gz"
      sha256 "d6bc40af11b0cd6cd7df5e16c7132971fa86cbaefcee63ecc960f86d9044c21d"
    end

    on_intel do
      url "https://github.com/wytzeh197/Gyro/releases/download/v0.2.3/gyro-cli-#{version}-x86_64-apple-darwin.tar.gz"
      sha256 "14c44696d527ce5745f7f704b40ab33b4aa229accbeeaa57c34617991a4b14b6"
    end
  end

  def install
    bin.install "gyro"
    generate_completions_from_executable(bin/"gyro", "completions")
  end

  test do
    assert_match version.to_s, shell_output("#{bin}/gyro --version")
    assert_match 'gyro.cli.v1', shell_output("#{bin}/gyro doctor --json")
  end
end
