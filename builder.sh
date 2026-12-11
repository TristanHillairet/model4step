mkdir -p data/raw
mkdir -p data/processed
mkdir -p outputs 

INSEE = ""

while [[ $# -gt 0 ]]; do
    case "$1" in 
        --insee)
            INSEE=True
            shift
            ;;
        *)
            shift
            ;;
    esac
done

if [[ "$INSEE" == "True" ]]; then

    URL="https://www.insee.fr/fr/statistiques/fichier/7655475/Filosofi2019_carreaux_200m_gpkg.zip"

    curl -L "$URL" -o data/raw/Filosofi2019_carreaux_200m_gpkg.zip

    echo "Downloaded INSEE data."

    unzip -o data/raw/Filosofi2019_carreaux_200m_gpkg.zip

    7z x data/raw/Filosofi2019_carreaux_200m_gpkg.7z

    rm data/raw/Filosofi2019_carreaux_200m_gpkg.zip
    rm data/raw/Filosofi2019_carreaux_200m_gpkg.7z

fi