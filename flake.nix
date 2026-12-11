
{
  description = "flake of lies and deceit";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { 
        inherit system;
        config.rocmSupport = true;
        
        };

      distance = pkgs.python312Packages.buildPythonPackage rec {
              pname = "distance";
              version = "0.1.3";
              pyproject = true;
              build-system = [ pkgs.python312Packages.setuptools ];

              src = pkgs.fetchurl {
                url = "https://files.pythonhosted.org/packages/source/D/Distance/Distance-0.1.3.tar.gz";
                hash = "sha256-YIB1hPW2AD9cUhqnPzn1H2Md475czMWh1nFm/L8NRVE=";
              };

              doCheck = false;
            };

    in {
        packages.${system}.libopus = pkgs.libopus;
      devShells.${system}.default = pkgs.mkShell {
        packages = with pkgs; [
          git
          curl
          wget
          gcc

          rocmPackages.rocminfo
          rocmPackages.rocm-smi
          binutils
          autoconf
          automake
          ffmpeg
          sqlite
          libtool
          bison
          flex
          gperf
          texinfo
          help2man
          portaudio
          perl
          (python312.withPackages(ps: with ps; [
            nextcord
            python-dotenv
            aiosqlite
            yt-dlp
            numpy 
            numba 
            
            (buildPythonPackage rec {
              pname = "g2p_en";
              version = "2.1.0";
              pyproject = true;
              build-system = [ setuptools ];

              src = pkgs.fetchurl {
                url = "https://files.pythonhosted.org/packages/5f/22/2c7acbe6164ed6cfd4301e9ad2dbde69c68d22268a0f9b5b0ee6052ed3ab/g2p_en-2.1.0.tar.gz";
                hash = "sha256-MuyxGYJ6OxDqjBGXJ29OpPRAcK5Wy70B8PJhh19Valg=";
              };


              propagatedBuildInputs = [
                numpy
                nltk
                distance
                inflect
              ];

              doCheck = false;
            })
            nltk
            pynacl
            distance
            inflect
            
          ]))
          gmp
          uv
          mpfr
          file
          espeak-ng
          libopus
          which
          libz
          stdenv.cc.cc.lib
          zlib
          jq
        ];
      shellHook = ''

  export LD_LIBRARY_PATH="${pkgs.lib.makeLibraryPath [
    pkgs.stdenv.cc.cc.lib
    pkgs.zlib
    pkgs.libopus
    pkgs.portaudio
  ]}"

  source .venv/bin/activate
    export PS1="(nix flake) izzy@nixos:~/sillywilly $ "
  '';
      };

    };
}
