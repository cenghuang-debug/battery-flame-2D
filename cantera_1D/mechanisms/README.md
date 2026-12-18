# Chemical mechanism

The calculations use the San Diego mechanism, release 2016-12-14. Its files are not redistributed
here, because the source page states no licence. To obtain the Cantera input file:

1. Download from https://web.eng.ucsd.edu/mae/groups/combustion/mechanism.html
   - `sandiego20161214_mechCK.txt` (mechanism)
   - `sandiego20160815_therm.txt` (thermodynamic data)
   - `sandiego20160815_trans.txt` (transport data)
2. Put the three files in `cantera_1D/mechanisms/sandiego20161214/` and convert them there
   (Cantera 3.2.0):

   ```
   ck2yaml --input=sandiego20161214_mechCK.txt --thermo=sandiego20160815_therm.txt \
           --transport=sandiego20160815_trans.txt --output=sandiego20161214.yaml
   ```

The result should contain 59 species and 271 reactions. The conversion warns about small cp/h
discontinuities at 1000 K for a few minor low-temperature species.

Citation: Chemical-Kinetic Mechanisms for Combustion Applications, San Diego Mechanism web page,
Mechanical and Aerospace Engineering (Combustion Research), University of California at San Diego,
https://web.eng.ucsd.edu/mae/groups/combustion/mechanism.html.
