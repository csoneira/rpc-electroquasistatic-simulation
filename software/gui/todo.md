# GUI follow-up

- The simulation screen can display live progress without changing solver code: `run_proposal.py` already reports overall proposal progress, and the GUI streams those percentage lines into its progress bar. The GUI launches the runner unbuffered so updates arrive while a run is active.



make a proper revision on the config files making sure that the physics and computation are correctly
  splitted. also let's revise that the abstract experiments are adequate for each case. FOr example the
  DFH geometry is clearly wrong for the staggered cases: some columns of spacers are completely aligned.
  Also the lippman riegler comparison is poorly written: you can see that the spacers are totally bad:
  there is only one, in one side, not with full length. Also the marq tof tracker has no spacers, and i
  think it should. And also the minitrasgo one i want it to have one more abstract proposal which is
  with aligned spacers. Also, generally, most of the side dimensions of the RPCs are totally bad:
  minitrasgo is not 300mmx300mm, the lippman riegler case as well, etc... Also the worlds can be better
  determined: for example for the microgap case its very clear that the world is too large
