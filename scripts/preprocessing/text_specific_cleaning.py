from pathlib import Path
import argparse

from tmlib.specific_cleaning import remove_line_numbers

def apply_preprocessing(file_path, output_path, fns):
    print(f"Opening {file_path}")
    file_path = Path(file_path)
    with open(file_path, "r") as in_f:
        in_lines = in_f.readlines()

    out_lines = in_lines
    for fn in fns:
        print(f"Applying {fn} step")
        out_lines = fn(out_lines)
    out_text = ''.join(out_lines)

    output_path = Path(output_path)
    output_path.mkdir(exist_ok=True)
    out_file_path = (output_path / (file_path.stem + "_ clean_complete")).with_suffix(".txt")
    with open(out_file_path, "w") as out_f:
        print(f"Writing {out_file_path}")
        out_f.write(out_text)

parser = argparse.ArgumentParser()
parser.add_argument("--root-data-dir", required=True, type=Path)
parser.add_argument("--unfinished-data-dir", type=Path, help="Optional separate root for unfinished decades")
args = parser.parse_args()
root_data_dir = args.root_data_dir
unfinished_data_dir = args.unfinished_data_dir or root_data_dir

base_dir = root_data_dir / "1961-1970"
#apply_preprocessing(
#    root_data_dir / "1961-1970/extracted_raw/Violette-Leduc_La_Bâtarde_1964_raw.txt",
#    root_data_dir / "1961-1970/ clean_complete",
#    [remove_double_spaces] 
#)

# apply_preprocessing(
#     root_data_dir / "1961-1970/manually_cleaned/Cixous_Hélène_Dedans_1969_raw.txt",
#     root_data_dir / "1961-1970/ clean_complete",
#     [dedans] 
# )

# 1971-1980
base_dir = root_data_dir / "1971-1980"
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Ernaux_Annie_Les_Armoires_vides_1974_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_special_unicode_characters]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Annie_Ernaux_Annie_Ce_qu_ils_disent_ou_rien_1977_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_special_unicode_characters]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Simone_de_Beauvoir_Tout_compte_fait_1972_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_special_unicode_characters]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Chaix_Marie_Les_silences_ou_la_vie_d_une_femme_1976_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_line_that_contains_only_a_number]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Valérie_Valère_Le_Pavillon_Des_Enfants_Fous_1978_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_line_that_contains_only_a_number]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Leduc_Violette_La_chasse_à_l_amour_1973_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [
#         remove_line_that_contains_only_a_number, 
#         remove_line_if_contains_just_a_roman_number
#     ]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Oldenbourg-Zoe_Visages d_un Autoportrait_1977_pages_7_360_transcript.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_special_unicode_characters]
# )
# 1971-1980
# base_dir = root_data_dir / "1981-1990"

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Marguerite_Duras_L_Amant_1984_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_special_unicode_characters]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Marguerite_Duras_La_douleur_1985_raw.txt",
#     Path(base_dir) / " clean_complete",
#     [remove_special_unicode_characters]
# )
base_dir = root_data_dir / "1991-2000"

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Christine_Angot_L_inceste_1999_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Annie_Ernaux_Passion_simple_1992_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )
apply_preprocessing(
    Path(base_dir) / "extracted_raw/Christine_Angot_Quitter_la_ville_2000_raw.txt",
    Path(base_dir) / "clean_complete",
    [remove_line_numbers]
)
base_dir = root_data_dir / "2001-2010"
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Benoîte_Groult_Mon_évasion_autobiographie_2008_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )

# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Catherine_Cusset_Confessions_d_une_radine_2004_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )

base_dir = unfinished_data_dir / "1931-1940"
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Geneviève_Fauconnier_Claude_1933_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Irène_Némirovsky_Les_Chiens_et_les_Loups_1940_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )
base_dir = unfinished_data_dir / "1941-1950"
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Marie_Louise_Taos_Amrouche_Jacinthe_noire_1947_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )
# "Mémoires d'une jeune fille rangée"
# "J'ai quinze ans et je ne veux pas mourir"
# "Il n'est pas si facile de vivre"
base_dir = unfinished_data_dir / "1951-1960"
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Simone_de_Beauvoir_Mémoires_d_une_jeune_fille_rangée_1960_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Arnothy_Christine_J_ai_quinze_ans_et_je_ne_veux_pas_mourir_1955_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )
# apply_preprocessing(
#     Path(base_dir) / "manually_cleaned/Arnothy_Christine_Il_n_est_pas_si_facile_de_vivre_1957_raw.txt",
#     Path(base_dir) / "clean_complete",
#     [remove_line_numbers]
# )

